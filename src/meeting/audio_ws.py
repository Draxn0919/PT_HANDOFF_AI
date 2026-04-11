"""
Consumer/Producer del WebSocket de audio del bot de Recall.ai.

Recall empuja frames PCM 16kHz via WS. Usamos dos coroutines:
- inbound_consumer: recibe audio, agrupa por turno (usando speech_start/end), encola.
- outbound_producer: drena la cola de audio del TTS y lo empuja al WS.

Recall acepta audio outbound en el mismo formato (PCM 16kHz mono).
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class Turn:
    """Un turno de habla acumulado desde el WS."""

    participant_id: str | int | None
    pcm_bytes: bytes
    is_bot: bool = False


@dataclass
class WSState:
    """Estado compartido entre consumer y producer."""

    bot_is_speaking: asyncio.Event = field(default_factory=asyncio.Event)
    user_interrupted: asyncio.Event = field(default_factory=asyncio.Event)
    bot_participant_id: str | int | None = None


async def inbound_consumer(
    ws,
    inbound_queue: asyncio.Queue[Turn],
    state: WSState,
) -> None:
    """Consume frames del WS, delimita turnos, encola cuando un turno termina.

    Filtra los frames del propio bot (no queremos transcribir nuestras respuestas).
    Al detectar que el usuario empieza a hablar mientras el bot habla, marca
    `user_interrupted` para activar barge-in en el producer.
    """
    current_buffer = bytearray()
    current_participant: str | int | None = None

    async for raw in ws:
        try:
            evt = json.loads(raw) if isinstance(raw, (str, bytes)) else raw
        except json.JSONDecodeError:
            logger.debug("Frame no-JSON ignorado (len=%s).", len(raw) if raw else 0)
            continue

        event_type = evt.get("event") or evt.get("type")
        data = evt.get("data") or {}
        participant_id = data.get("participant_id") or evt.get("participant_id")

        if event_type in ("participant_joined", "participant_join") and data.get("is_host") is False:
            # Posiblemente el propio bot — marcarlo si coincide con nuestro bot_name
            continue

        if event_type == "speech_start":
            current_participant = participant_id
            current_buffer.clear()
            is_bot = participant_id == state.bot_participant_id
            if not is_bot and state.bot_is_speaking.is_set():
                # Barge-in: el usuario interrumpió
                state.user_interrupted.set()
                logger.info("Barge-in detectado (participant=%s).", participant_id)
            continue

        if event_type == "speech_end":
            if current_participant == state.bot_participant_id:
                current_buffer.clear()
                current_participant = None
                continue
            if current_buffer:
                await inbound_queue.put(
                    Turn(
                        participant_id=current_participant,
                        pcm_bytes=bytes(current_buffer),
                        is_bot=False,
                    )
                )
            current_buffer.clear()
            current_participant = None
            continue

        if event_type in ("audio_mixed_raw", "audio_participant_raw", "audio"):
            b64 = data.get("buffer") or data.get("audio") or evt.get("audio")
            if not b64:
                continue
            try:
                pcm = base64.b64decode(b64)
            except Exception:
                logger.debug("No se pudo decodificar audio frame.")
                continue
            if participant_id == state.bot_participant_id:
                continue
            current_buffer.extend(pcm)


async def outbound_producer(
    ws,
    outbound_queue: asyncio.Queue[bytes],
    state: WSState,
) -> None:
    """Drena chunks de audio del TTS y los empuja al WS del bot.

    Si detecta `user_interrupted`, vacía la cola y espera al próximo chunk
    (barge-in simple — el siguiente `synthesize` tomará el turno actual).
    """
    while True:
        chunk = await outbound_queue.get()
        if chunk is None:
            break

        if state.user_interrupted.is_set():
            # Descarta todo lo pendiente
            while not outbound_queue.empty():
                try:
                    outbound_queue.get_nowait()
                except asyncio.QueueEmpty:
                    break
            state.user_interrupted.clear()
            state.bot_is_speaking.clear()
            continue

        state.bot_is_speaking.set()
        try:
            payload = json.dumps(
                {
                    "event": "audio_output",
                    "data": {"buffer": base64.b64encode(chunk).decode("ascii")},
                }
            )
            await ws.send(payload)
        except Exception:
            logger.exception("Fallo enviando audio al WS.")
            break

    state.bot_is_speaking.clear()
