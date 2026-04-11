"""
Cliente ElevenLabs Speech-to-Text.

Usamos el endpoint REST de transcripción con el modelo configurado
(`scribe_v1` por defecto). Batch por turno — el consumer del WS
cierra cada turno en `speech_end` y lo pasa completo.
"""

from __future__ import annotations

import io
import logging
import wave

import httpx

from src.config.settings import settings

logger = logging.getLogger(__name__)

_ELEVENLABS_STT_URL = "https://api.elevenlabs.io/v1/speech-to-text"


def _pcm16_to_wav_bytes(pcm: bytes, sample_rate: int = 16000) -> bytes:
    """Envuelve PCM16 mono raw en un contenedor WAV en memoria."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm)
    return buf.getvalue()


async def transcribe(pcm_bytes: bytes, language_code: str = "spa") -> str:
    """Transcribe un buffer PCM 16kHz mono via ElevenLabs STT.

    Args:
        pcm_bytes: audio crudo PCM16 mono 16kHz.
        language_code: código ISO de idioma (spa=español).

    Returns:
        Texto transcrito. Vacío si la API falla o no hay audio detectable.
    """
    if not settings.elevenlabs_api_key:
        logger.warning("ELEVENLABS_API_KEY vacío — STT deshabilitado.")
        return ""
    if not pcm_bytes:
        return ""

    wav = _pcm16_to_wav_bytes(pcm_bytes)
    files = {"file": ("turn.wav", wav, "audio/wav")}
    data = {
        "model_id": settings.elevenlabs_model_id_stt,
        "language_code": language_code,
    }
    headers = {"xi-api-key": settings.elevenlabs_api_key}

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                _ELEVENLABS_STT_URL,
                files=files,
                data=data,
                headers=headers,
            )
            resp.raise_for_status()
            payload = resp.json()
    except Exception:
        logger.exception("Fallo en STT de ElevenLabs.")
        return ""

    text = (payload.get("text") or "").strip()
    logger.debug("STT → %r", text[:100])
    return text
