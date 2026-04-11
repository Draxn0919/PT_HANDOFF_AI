"""
Cliente ElevenLabs Text-to-Speech.

Dos modos:
- `synthesize_mp3(text) -> bytes`: devuelve el MP3 completo. Lo usamos
  para subirlo a Recall vía `/output_audio/` (Recall exige MP3).
- `synthesize(text)`: streaming PCM legacy (lo dejamos por si después
  hacemos audio bidireccional real).
"""

from __future__ import annotations

import logging
from typing import AsyncIterator

import httpx

from src.config.settings import settings

logger = logging.getLogger(__name__)


async def synthesize_mp3(text: str) -> bytes:
    """Sintetiza texto y devuelve el archivo MP3 completo.

    Recall's `/api/v1/bot/{id}/output_audio/` acepta un MP3 en base64.
    No hace falta streaming — la call es "reproducí este archivo".
    """
    if not settings.elevenlabs_api_key or not settings.elevenlabs_voice_id:
        logger.warning("ELEVENLABS_API_KEY/VOICE_ID vacíos — TTS deshabilitado.")
        return b""
    if not text.strip():
        return b""

    url = (
        f"https://api.elevenlabs.io/v1/text-to-speech/"
        f"{settings.elevenlabs_voice_id}"
        f"?output_format=mp3_44100_128"
    )
    headers = {
        "xi-api-key": settings.elevenlabs_api_key,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    payload = {
        "text": text,
        "model_id": settings.elevenlabs_model_id_tts,
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code >= 400:
                logger.error(
                    "ElevenLabs TTS fallo %s: %s", resp.status_code, resp.text[:300]
                )
                resp.raise_for_status()
            return resp.content
    except Exception:
        logger.exception("Fallo en TTS de ElevenLabs.")
        return b""


async def synthesize(text: str) -> AsyncIterator[bytes]:
    """Streaming PCM (legacy, no usado actualmente en el pipeline)."""
    mp3 = await synthesize_mp3(text)
    if mp3:
        yield mp3
