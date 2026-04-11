"""
Servidor WebSocket para recibir audio real-time de un bot de Recall.ai.

Recall NO abre un WS: Recall se conecta A NOSOTROS. El flujo es:
    1. Arrancamos `websockets.serve(...)` escuchando en un puerto.
    2. Exponemos ese puerto al mundo (ngrok → wss://....ngrok-free.app).
    3. Creamos el bot con `recording_config.realtime_endpoints[].url`.
    4. Cuando el bot entra al meet, Recall abre la conexión y empieza a
       empujar eventos JSON.

Formato real observado (scripts/probe_recall_ws.py):

    {
      "event": "audio_mixed_raw.data",
      "data": {
        "data": {"buffer": "<base64 PCM s16le 16kHz mono>"},
        ...
      }
    }

Estrategia de turnos: Recall puede o no mandar `participant_events.speech_on/off`.
Para ser robustos, **bufferamos audio continuamente y flushamos como un turno
cada N segundos**. STT (ElevenLabs scribe) maneja silencio + speech sin drama.
Si llegan speech_on/off los logueamos pero no dependemos de ellos.

Outbound: el real-time endpoint de Recall es read-only. Para que el bot
hable en el meet hay que usar `/api/v1/bot/{id}/output_audio/` (TODO).
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import time
from dataclasses import dataclass, field

import websockets

logger = logging.getLogger(__name__)


# Cada cuántos segundos de audio acumulado emitimos un "turno" al pipeline.
# 4s da ventanas cortas pero suficientes para una frase normal.
TURN_WINDOW_SECONDS = 4.0

# Cuántos eventos no-audio logueamos completos al inicio (para debug de shape).
DEBUG_DUMP_EVENTS = 15


@dataclass
class Turn:
    """Un turno de habla acumulado desde el WS."""

    participant_id: str | int | None
    participant_name: str | None
    pcm_bytes: bytes


@dataclass
class WSServer:
    """Handle del WS server del pipeline."""

    host: str
    port: int
    inbound_queue: asyncio.Queue
    server: websockets.WebSocketServer | None = None
    connection_ready: asyncio.Event = field(default_factory=asyncio.Event)
    connection_closed: asyncio.Event = field(default_factory=asyncio.Event)


def _extract_audio_b64(event: dict) -> str | None:
    """Decodifica el campo buffer del evento audio_mixed_raw.data."""
    data = event.get("data")
    if not isinstance(data, dict):
        return None
    inner = data.get("data")
    if isinstance(inner, dict):
        return inner.get("buffer")
    return data.get("buffer")


def _extract_participant(event: dict) -> tuple[str | int | None, str | None]:
    """Extrae (id, name) de un evento participant_events.*

    Shape real (confirmada en prod):
        event.data.data.participant.{id, name, is_host}
    """
    data = event.get("data") or {}
    inner = data.get("data") or {}
    participant = inner.get("participant") if isinstance(inner, dict) else None
    if not isinstance(participant, dict):
        return None, None
    return participant.get("id"), participant.get("name")


async def _flush_turn(buffer: bytearray, queue: asyncio.Queue) -> None:
    """Si hay audio acumulado, lo emite como Turn al pipeline."""
    if not buffer:
        return
    turn = Turn(
        participant_id=None,
        participant_name="mixed",
        pcm_bytes=bytes(buffer),
    )
    await queue.put(turn)
    logger.info("[WS] Turn encolado (flush): bytes=%d", len(turn.pcm_bytes))
    buffer.clear()


async def _handle_connection(ws, server: WSServer) -> None:
    """Handler de la conexión entrante de Recall."""
    logger.info("[WS] Bot de Recall conectado desde %s", getattr(ws, "remote_address", "?"))
    server.connection_ready.set()

    buffer = bytearray()
    frame_count = 0
    non_audio_logged = 0
    last_flush = time.monotonic()

    try:
        async for raw in ws:
            if isinstance(raw, (bytes, bytearray)):
                continue
            try:
                event = json.loads(raw)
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

                # Flushamos por ventana de tiempo
                now = time.monotonic()
                if now - last_flush >= TURN_WINDOW_SECONDS and buffer:
                    await _flush_turn(buffer, server.inbound_queue)
                    last_flush = now
                continue

            # Eventos de participantes — los logueamos con nombre/id parseados.
            if event_type.startswith("participant_events."):
                pid, pname = _extract_participant(event)
                logger.info("[WS] %s: id=%s name=%s", event_type, pid, pname)
                continue

            # Cualquier otro evento: dump completo los primeros N para debug.
            if non_audio_logged < DEBUG_DUMP_EVENTS:
                non_audio_logged += 1
                snippet = json.dumps(event)[:500]
                logger.info("[WS] event=%s body=%s", event_type, snippet)
            else:
                logger.debug("[WS] event=%s", event_type)

    except websockets.exceptions.ConnectionClosed as e:
        logger.info("[WS] Conexión cerrada por Recall: code=%s reason=%s", e.code, e.reason)
    finally:
        # Flush final si queda algo en el buffer
        if buffer:
            await _flush_turn(buffer, server.inbound_queue)
        server.connection_closed.set()
        logger.info(
            "[WS] Handler terminado. Frames audio recibidos: %d  non-audio logged: %d",
            frame_count,
            non_audio_logged,
        )


async def start_ws_server(
    host: str,
    port: int,
    inbound_queue: asyncio.Queue,
) -> WSServer:
    """Arranca el WS server y devuelve el handle."""
    server_handle = WSServer(host=host, port=port, inbound_queue=inbound_queue)

    async def _handler(ws):
        await _handle_connection(ws, server_handle)

    server_handle.server = await websockets.serve(_handler, host, port)
    logger.info("[WS] Server escuchando en %s:%d", host, port)
    return server_handle


async def stop_ws_server(server_handle: WSServer) -> None:
    """Cierra el WS server limpiamente."""
    if server_handle.server is not None:
        server_handle.server.close()
        await server_handle.server.wait_closed()
        logger.info("[WS] Server detenido.")
