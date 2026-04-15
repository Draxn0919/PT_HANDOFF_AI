"""
Pipeline principal de voz por sesión.

Orden de arranque (importante):

    1. Arrancamos el WS server en `settings` (host/port locales).
    2. Creamos el bot vía Recall, que incluye `recording_config.realtime_endpoints`
       apuntando a `RECALL_WS_PUBLIC_URL` (por ejemplo una URL de ngrok).
    3. Esperamos a que Recall abra la conexión contra nuestro server.
    4. Loop principal: inbound_queue → STT → graph.ainvoke → TTS → log
       (outbound a Recall es una API separada, no este WS).

El real-time endpoint de Recall es read-only: para que el bot "hable"
en el meet hay que usar `/api/v1/bot/{id}/output_audio/`. MVP actual:
sólo escuchamos y logueamos la respuesta del agente — el paso de
"hablar de vuelta" queda como TODO explícito.
"""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from langchain_core.messages import HumanMessage

from src.config.settings import settings
from src.meeting import stt, tts
from src.meeting.audio_ws import Turn, WSServer, start_ws_server, stop_ws_server

if TYPE_CHECKING:
    from src.agent.tools import HandoffToolRuntime
    from src.meeting.bot_client import RecallBotClient
    from src.observability.langsmith_setup import SessionTraceConfig

logger = logging.getLogger(__name__)

WS_HOST = "0.0.0.0"
WS_PORT = 8765


@dataclass
class PipelineResult:
    """Resumen del pipeline al terminar la sesión."""

    turns_processed: int = 0
    transcript: list[dict] = field(default_factory=list)
    outcome: str = "completed"


async def start_ws(inbound_queue: asyncio.Queue) -> WSServer:
    """Helper: arranca el WS server ANTES de crear el bot."""
    return await start_ws_server(WS_HOST, WS_PORT, inbound_queue)


async def run_pipeline(
    graph,
    runtime: "HandoffToolRuntime",
    server_handle: WSServer,
    trace_config: "SessionTraceConfig",
    bot_client: "RecallBotClient | None" = None,
    bot_id: str | None = None,
    max_idle_seconds: int = 900,
    connection_wait_seconds: int = 120,
) -> PipelineResult:
    """Corre el bucle principal hasta que el meeting termine o haya idle.

    Precondición: `server_handle` viene de `start_ws(inbound_queue)` y el
    bot de Recall ya fue creado apuntando a `RECALL_WS_PUBLIC_URL`.

    Termina cuando:
    - La conexión WS del bot se cierra (meeting terminó).
    - No llegan turnos por `max_idle_seconds`.
    """
    result = PipelineResult()
    inbound_q = server_handle.inbound_queue

    logger.info(
        "Esperando que Recall abra la conexión WS (timeout %ss)...",
        connection_wait_seconds,
    )
    try:
        await asyncio.wait_for(
            server_handle.connection_ready.wait(),
            timeout=connection_wait_seconds,
        )
    except asyncio.TimeoutError:
        logger.error("Recall no conectó al WS en %ss — abortando.", connection_wait_seconds)
        result.outcome = "failed_no_connection"
        return result

    logger.info("Conexión WS establecida — entrando al loop de turnos.")

    try:
        while True:
            if server_handle.connection_closed.is_set() and inbound_q.empty():
                logger.info("WS cerrado — meeting terminó.")
                result.outcome = "completed"
                break

            try:
                turn: Turn = await asyncio.wait_for(
                    inbound_q.get(),
                    timeout=max_idle_seconds,
                )
            except asyncio.TimeoutError:
                logger.info("Idle %ss — cerrando sesión por inactividad.", max_idle_seconds)
                result.outcome = "abandoned"
                break

            try:
                text = await stt.transcribe(turn.pcm_bytes)
            except Exception:
                logger.exception("STT falló — ignoro turno.")
                continue

            if not text:
                continue
            # Scribe describe ruido ambiente entre paréntesis
            # (e.g. "(sonido de videojuego)") y a veces alucina texto en silencio.
            # Quitamos esas descripciones del texto antes de evaluar.
            cleaned = re.sub(r"\s*\([^)]*\)\s*", " ", text).strip(" .,")
            if not cleaned:
                logger.debug("Turn solo con descripciones de ruido ignorado: %r", text)
                continue
            if len(cleaned.split()) < settings.session_min_words_to_invoke:
                logger.debug("Turn corto ignorado: %r", text)
                continue
            text = cleaned

            result.transcript.append(
                {
                    "role": "user",
                    "content": text,
                    "ts": datetime.now(timezone.utc).isoformat(),
                    "participant": turn.participant_name or turn.participant_id,
                }
            )
            logger.info("User (%s) → %s", turn.participant_name or turn.participant_id, text)

            try:
                invocation = await graph.ainvoke(
                    {"messages": [HumanMessage(content=text)]},
                    config={
                        "configurable": {"thread_id": runtime.session_id},
                        "tags": trace_config.tags,
                        "metadata": trace_config.metadata,
                    },
                )
            except Exception:
                logger.exception("Fallo en graph.ainvoke — sigo.")
                continue

            last_msg = invocation["messages"][-1]
            reply = ""
            if hasattr(last_msg, "content"):
                reply = last_msg.content if isinstance(last_msg.content, str) else str(last_msg.content)
            if not reply:
                continue

            result.transcript.append(
                {
                    "role": "assistant",
                    "content": reply,
                    "ts": datetime.now(timezone.utc).isoformat(),
                }
            )
            result.turns_processed += 1
            logger.info("Agent → %s", reply[:200])

            try:
                mp3_bytes = await tts.synthesize_mp3(reply)
                if mp3_bytes and bot_client is not None and bot_id:
                    await bot_client.send_audio(bot_id, mp3_bytes)
                    # Estimamos la duración por longitud del texto
                    # (~18 chars/seg español a velocidad normal TTS)
                    # para silenciar la entrada mientras el bot habla.
                    est_duration = max(1.0, len(reply) / 18.0)
                    logger.info(
                        "Bot hablando ~%.1fs — descarto inbound durante ese lapso.",
                        est_duration,
                    )
                    await asyncio.sleep(est_duration)
                    drained = 0
                    while not inbound_q.empty():
                        try:
                            inbound_q.get_nowait()
                            drained += 1
                        except asyncio.QueueEmpty:
                            break
                    if drained:
                        logger.debug("Drené %d turnos del buffer post-TTS.", drained)
                elif mp3_bytes:
                    logger.info(
                        "TTS sintetizado (%d bytes) pero no hay bot_client — no se envía.",
                        len(mp3_bytes),
                    )
            except Exception:
                logger.exception("TTS/send_audio falló — sigo.")

    except Exception:
        logger.exception("Error no recuperable en el pipeline.")
        result.outcome = "escalated"
    finally:
        await stop_ws_server(server_handle)

    return result
