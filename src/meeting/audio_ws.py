"""
Servidor unificado (WebSocket de Recall + HTTP view-state) sobre aiohttp.

Por qué un solo puerto: ngrok/cloudflared free tunelean un único puerto
HTTP, y ese tunnel sirve tanto `wss://` (Recall) como `https://` (mirror
page en Vercel). Así evitamos un segundo tunnel y todo vive en `:8765`.

Rutas:
    GET  /                   → WebSocket para Recall (audio real-time).
    GET  /view/{session_id}  → Estado actual (lo que ve el aliado).
    POST /view/{session_id}  → Publicar estado (llamado desde el runner).

Formato del evento WS que manda Recall (shape real observada,
`scripts/probe_recall_ws.py`):
    {"event": "audio_mixed_raw.data", "data": {"data": {"buffer": "<b64 PCM>"}}}

Estrategia de turnos: bufferamos audio continuamente y flushamos cada
N segundos. Scribe (ElevenLabs) maneja silencio + speech sin drama.
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import time
from dataclasses import dataclass, field
from typing import Any

from aiohttp import WSMsgType, web

logger = logging.getLogger(__name__)


# Ventana corta (2.5s) para reducir alucinación de Scribe con silencio largo.
TURN_WINDOW_SECONDS = 2.5

# Eventos no-audio logueados completos al inicio (debug de shape).
DEBUG_DUMP_EVENTS = 15


@dataclass
class Turn:
    """Un turno de habla acumulado desde el WS."""

    participant_id: str | int | None
    participant_name: str | None
    pcm_bytes: bytes


@dataclass
class WSServer:
    """Handle del server combinado (WS + HTTP view-state)."""

    host: str
    port: int
    inbound_queue: asyncio.Queue
    view_state: dict[str, dict[str, Any]] = field(default_factory=dict)
    connection_ready: asyncio.Event = field(default_factory=asyncio.Event)
    connection_closed: asyncio.Event = field(default_factory=asyncio.Event)
    runner: web.AppRunner | None = None
    site: web.TCPSite | None = None


# ── helpers de parsing ─────────────────────────────────────
def _extract_audio_b64(event: dict) -> str | None:
    data = event.get("data")
    if not isinstance(data, dict):
        return None
    inner = data.get("data")
    if isinstance(inner, dict):
        return inner.get("buffer")
    return data.get("buffer")


def _extract_participant(event: dict) -> tuple[str | int | None, str | None]:
    data = event.get("data") or {}
    inner = data.get("data") or {}
    participant = inner.get("participant") if isinstance(inner, dict) else None
    if not isinstance(participant, dict):
        return None, None
    return participant.get("id"), participant.get("name")


async def _flush_turn(buffer: bytearray, queue: asyncio.Queue) -> None:
    if not buffer:
        return
    turn = Turn(participant_id=None, participant_name="mixed", pcm_bytes=bytes(buffer))
    await queue.put(turn)
    logger.info("[WS] Turn encolado (flush): bytes=%d", len(turn.pcm_bytes))
    buffer.clear()


# ── WS handler (Recall) ────────────────────────────────────
async def _ws_handler(request: web.Request) -> web.WebSocketResponse:
    ws = web.WebSocketResponse(max_msg_size=16 * 1024 * 1024)
    await ws.prepare(request)

    server: WSServer = request.app["ws_server"]
    logger.info("[WS] Bot de Recall conectado desde %s", request.remote)
    server.connection_ready.set()

    buffer = bytearray()
    frame_count = 0
    non_audio_logged = 0
    last_flush = time.monotonic()

    try:
        async for msg in ws:
            if msg.type == WSMsgType.BINARY:
                continue
            if msg.type == WSMsgType.ERROR:
                logger.warning("[WS] Error: %s", ws.exception())
                break
            if msg.type != WSMsgType.TEXT:
                continue
            try:
                event = json.loads(msg.data)
            except json.JSONDecodeError:
                logger.debug("[WS] Frame no-JSON ignorado.")
                continue

            event_type = event.get("event") or event.get("type") or ""

            if event_type == "audio_mixed_raw.data":
                frame_count += 1
                b64 = _extract_audio_b64(event)
                if not b64:
                    continue
                try:
                    buffer.extend(base64.b64decode(b64))
                except Exception:
                    logger.debug("[WS] Buffer base64 inválido.")
                    continue

                now = time.monotonic()
                if now - last_flush >= TURN_WINDOW_SECONDS and buffer:
                    await _flush_turn(buffer, server.inbound_queue)
                    last_flush = now
                continue

            if event_type.startswith("participant_events."):
                pid, pname = _extract_participant(event)
                logger.info("[WS] %s: id=%s name=%s", event_type, pid, pname)
                continue

            if non_audio_logged < DEBUG_DUMP_EVENTS:
                non_audio_logged += 1
                snippet = json.dumps(event)[:500]
                logger.info("[WS] event=%s body=%s", event_type, snippet)
            else:
                logger.debug("[WS] event=%s", event_type)
    finally:
        if buffer:
            await _flush_turn(buffer, server.inbound_queue)
        server.connection_closed.set()
        logger.info(
            "[WS] Handler terminado. Frames audio: %d  non-audio logged: %d",
            frame_count,
            non_audio_logged,
        )

    return ws


# ── HTTP view-state handlers ───────────────────────────────
def _cors_headers() -> dict[str, str]:
    return {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type, ngrok-skip-browser-warning",
    }


async def _get_view(request: web.Request) -> web.Response:
    server: WSServer = request.app["ws_server"]
    session_id = request.match_info["session_id"]
    state = server.view_state.get(session_id) or {"kind": "blank", "url": "about:blank"}
    return web.json_response(state, headers=_cors_headers())


async def _post_view(request: web.Request) -> web.Response:
    server: WSServer = request.app["ws_server"]
    session_id = request.match_info["session_id"]
    try:
        payload = await request.json()
    except Exception:
        return web.json_response(
            {"error": "invalid json"}, status=400, headers=_cors_headers()
        )
    if not isinstance(payload, dict) or "kind" not in payload:
        return web.json_response(
            {"error": "payload requires kind"}, status=400, headers=_cors_headers()
        )
    server.view_state[session_id] = payload
    logger.info("[view] session=%s → %s", session_id, payload)
    return web.json_response({"status": "ok"}, headers=_cors_headers())


async def _view_options(_: web.Request) -> web.Response:
    return web.Response(status=204, headers=_cors_headers())


async def _healthz(_: web.Request) -> web.Response:
    return web.Response(text="ok", headers=_cors_headers())


# ── lifecycle ──────────────────────────────────────────────
async def start_ws_server(
    host: str,
    port: int,
    inbound_queue: asyncio.Queue,
) -> WSServer:
    """Arranca el server combinado (WS + HTTP view-state) en `host:port`."""
    server = WSServer(host=host, port=port, inbound_queue=inbound_queue)

    app = web.Application()
    app["ws_server"] = server
    app.router.add_get("/", _ws_handler)
    app.router.add_get("/healthz", _healthz)
    app.router.add_get("/view/{session_id}", _get_view)
    app.router.add_post("/view/{session_id}", _post_view)
    app.router.add_route("OPTIONS", "/view/{session_id}", _view_options)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host, port)
    await site.start()
    server.runner = runner
    server.site = site

    logger.info("[WS] Server escuchando en %s:%d (WS `/` + view-state `/view/{{id}}`)", host, port)
    return server


async def stop_ws_server(server: WSServer) -> None:
    """Cierra el server combinado limpiamente."""
    if server.runner is not None:
        await server.runner.cleanup()
        logger.info("[WS] Server detenido.")
