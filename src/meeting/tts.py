"""
Cliente ElevenLabs Text-to-Speech (streaming).

Usamos el endpoint `/v1/text-to-speech/{voice_id}/stream` con
`output_format=pcm_16000` para que el audio pueda inyectarse directamente
en el WebSocket de Recall.ai sin conversión.
"""

from __future__ import annotations

import logging
from typing import AsyncIterator

import httpx

from src.config.settings import settings

logger = logging.getLogger(__name__)


async def synthesize(text: str) -> AsyncIterator[bytes]:
    """Sintetiza `text` y yieldea chunks PCM conforme se generan.

    Streaming reduce la latencia percibida: el primer chunk llega
    antes de que termine de generarse toda la frase.
    """
    if not settings.elevenlabs_api_key or not settings.elevenlabs_voice_id:
        logger.warning("ELEVENLABS_API_KEY/VOICE_ID vacíos — TTS deshabilitado.")
        return
    if not text.strip():
        return

    url = (
        f"https://api.elevenlabs.io/v1/text-to-speech/"
        f"{settings.elevenlabs_voice_id}/stream"
        f"?output_format={settings.elevenlabs_output_format}"
    )
    headers = {
        "xi-api-key": settings.elevenlabs_api_key,
        "Content-Type": "application/json",
        "Accept": "audio/pcm",
    }
    payload = {
        "text": text,
        "model_id": settings.elevenlabs_model_id_tts,
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream("POST", url, json=payload, headers=headers) as resp:
                resp.raise_for_status()
                async for chunk in resp.aiter_bytes(chunk_size=4096):
                    if chunk:
                        yield chunk
    except Exception:
        logger.exception("Fallo en TTS de ElevenLabs.")
        return
