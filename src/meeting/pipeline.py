"""
Pipeline principal de voz por sesión.

Conecta el WebSocket del bot de Recall con el agente LangGraph
mediante ElevenLabs STT/TTS. Orquesta:

    audio WS → STT → agent.ainvoke → TTS → audio WS

Implementa barge-in básico via `asyncio.Event`.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import TYPE_CHECKING

import websockets
from langchain_core.messages import HumanMessage

from src.config.settings import settings
from src.meeting import stt, tts
from src.meeting.audio_ws import Turn, WSState, inbound_consumer, outbound_producer

if TYPE_CHECKING:
    from src.agent.tools import HandoffToolRuntime
    from src.meeting.bot_client import BotHandle
    from src.observability.langsmith_setup import SessionTraceConfig

logger = logging.getLogger(__name__)


@dataclass
class PipelineResult:
    """Resumen del pipeline al terminar la sesión."""

    turns_processed: int = 0
    transcript: list[dict] = field(default_factory=list)
    outcome: str = "completed"


async def _synthesize_and_enqueue(
    reply: str,
    outbound_queue: asyncio.Queue,
    state: WSState,
) -> None:
    """Sintetiza una respuesta y la pone en la cola outbound por chunks."""
    async for chunk in tts.synthesize(reply):
        if state.user_interrupted.is_set():
            return
        await outbound_queue.put(chunk)


async def run_pipeline(
    graph,
    runtime: "HandoffToolRuntime",
    bot_handle: "BotHandle",
    trace_config: "SessionTraceConfig",
    max_idle_seconds: int = 600,
) -> PipelineResult:
    """Corre el bucle principal de una sesión hasta que se detenga.

    Termina cuando:
    - El WS se cierra (meeting termina).
    - No hay turnos por `max_idle_seconds` consecutivos.
    - Se recibe una excepción no recuperable.
    """
    result = PipelineResult()
    state = WSState()
    inbound_q: asyncio.Queue[Turn] = asyncio.Queue()
    outbound_q: asyncio.Queue = asyncio.Queue()

    logger.info("Conectando WS del bot %s → %s", bot_handle.bot_id, bot_handle.ws_url)

    try:
        async with websockets.connect(bot_handle.ws_url) as ws:
            consumer_task = asyncio.create_task(inbound_consumer(ws, inbound_q, state))
            producer_task = asyncio.create_task(outbound_producer(ws, outbound_q, state))

            try:
                while True:
                    try:
                        turn: Turn = await asyncio.wait_for(
                            inbound_q.get(),
                            timeout=max_idle_seconds,
                        )
                    except asyncio.TimeoutError:
                        logger.info(
                            "Idle %ss — cerrando sesión por inactividad.",
                            max_idle_seconds,
                        )
                        result.outcome = "abandoned"
                        break

                    if turn.is_bot:
                        continue

                    text = await stt.transcribe(turn.pcm_bytes)
                    if not text:
                        continue
                    if len(text.split()) < settings.session_min_words_to_invoke:
                        logger.debug("Turn corto ignorado: %r", text)
                        continue

                    result.transcript.append(
                        {
                            "role": "user",
                            "content": text,
                            "ts": datetime.now(timezone.utc).isoformat(),
                        }
                    )
                    logger.info("User → %s", text)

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

                    reply = ""
                    last_msg = invocation["messages"][-1]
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
                    logger.info("Agent → %s", reply[:120])

                    await _synthesize_and_enqueue(reply, outbound_q, state)

            finally:
                consumer_task.cancel()
                producer_task.cancel()
                await asyncio.gather(consumer_task, producer_task, return_exceptions=True)

    except websockets.exceptions.ConnectionClosed:
        logger.info("WS del bot cerrado — meeting terminó.")
        result.outcome = "completed"
    except Exception:
        logger.exception("Error no recuperable en el pipeline.")
        result.outcome = "escalated"

    return result
