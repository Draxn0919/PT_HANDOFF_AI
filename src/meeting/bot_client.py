"""
Cliente para Recall.ai — crea bots que joinean un Google Meet y
empujan eventos real-time (audio + participantes) hacia un WS público
que levantamos nosotros.

Docs: https://docs.recall.ai/docs/real-time-websocket-endpoints

Payload confirmado contra la API (`scripts/create_bot_realtime.py`):

    {
      "meeting_url": "...",
      "bot_name": "...",
      "recording_config": {
        "audio_mixed_raw": {},         # habilitar artifact
        "realtime_endpoints": [{
          "type": "websocket",
          "url": "wss://<public>/",
          "events": [
            "audio_mixed_raw.data",
            "participant_events.join",
            "participant_events.leave",
            "participant_events.speech_on",
            "participant_events.speech_off"
          ]
        }]
      }
    }
"""

from __future__ import annotations

import base64
import logging
from dataclasses import dataclass

import httpx

from src.config.settings import settings

logger = logging.getLogger(__name__)


REALTIME_EVENTS = [
    "audio_mixed_raw.data",
    "participant_events.join",
    "participant_events.leave",
    "participant_events.speech_on",
    "participant_events.speech_off",
]


@dataclass
class BotHandle:
    """Handle mínimo que necesita el pipeline para operar el bot."""

    bot_id: str
    meeting_url: str
    ws_public_url: str


class RecallBotClient:
    """Cliente HTTP sobre la API de Recall.ai."""

    def __init__(self) -> None:
        if not settings.recall_api_key:
            raise ValueError(
                "RECALL_API_KEY vacío — no se puede crear un bot. "
                "Conseguir API key en https://www.recall.ai/"
            )
        if not settings.recall_ws_public_url:
            raise ValueError(
                "RECALL_WS_PUBLIC_URL vacío — Recall necesita una URL wss:// "
                "pública a la que conectarse. Exponé el WS server via ngrok."
            )
        self._base_url = settings.recall_api_base_url.rstrip("/")
        self._headers = {
            "Authorization": f"Token {settings.recall_api_key}",
            "Content-Type": "application/json",
        }

    async def create_bot(self, meeting_url: str, bot_name: str | None = None) -> BotHandle:
        """Crea un bot y lo hace joinear la reunión."""
        ws_url = settings.recall_ws_public_url
        payload = {
            "meeting_url": meeting_url,
            "bot_name": bot_name or settings.recall_bot_name,
            "recording_config": {
                "audio_mixed_raw": {},
                "realtime_endpoints": [
                    {
                        "type": "websocket",
                        "url": ws_url,
                        "events": REALTIME_EVENTS,
                    }
                ],
            },
        }

        async with httpx.AsyncClient(timeout=30.0, headers=self._headers) as client:
            resp = await client.post(f"{self._base_url}/api/v1/bot/", json=payload)
            if resp.status_code >= 400:
                logger.error("Recall POST /bot/ fallo %s: %s", resp.status_code, resp.text[:500])
            resp.raise_for_status()
            data = resp.json()

        bot_id = data["id"]
        logger.info("Recall bot creado: id=%s meeting=%s ws=%s", bot_id, meeting_url, ws_url)
        return BotHandle(bot_id=bot_id, meeting_url=meeting_url, ws_public_url=ws_url)

    async def send_audio(self, bot_id: str, mp3_bytes: bytes) -> bool:
        """Reproduce un MP3 como si fuera la voz del bot en el meeting.

        Recall docs: POST /api/v1/bot/{id}/output_audio/
        Payload: {"kind": "mp3", "b64_data": "<base64 del mp3>"}.

        Devuelve True si Recall aceptó el audio, False si hubo error.
        La call es async del lado de Recall — retorna casi al instante,
        el audio se reproduce progresivamente en el meet.
        """
        if not mp3_bytes:
            return False
        payload = {
            "kind": "mp3",
            "b64_data": base64.b64encode(mp3_bytes).decode("ascii"),
        }
        async with httpx.AsyncClient(timeout=30.0, headers=self._headers) as client:
            try:
                resp = await client.post(
                    f"{self._base_url}/api/v1/bot/{bot_id}/output_audio/",
                    json=payload,
                )
                if resp.status_code >= 400:
                    logger.error(
                        "Recall output_audio fallo %s: %s",
                        resp.status_code,
                        resp.text[:300],
                    )
                    return False
                logger.info(
                    "Recall bot %s → audio enviado (%d bytes mp3)",
                    bot_id,
                    len(mp3_bytes),
                )
                return True
            except Exception:
                logger.exception("Fallo send_audio(%s).", bot_id)
                return False

    async def stop_bot(self, bot_id: str) -> None:
        """Envía leave_call al bot — termina la sesión de forma limpia."""
        async with httpx.AsyncClient(timeout=30.0, headers=self._headers) as client:
            try:
                resp = await client.post(f"{self._base_url}/api/v1/bot/{bot_id}/leave_call/")
                resp.raise_for_status()
                logger.info("Recall bot %s salió del meeting.", bot_id)
            except Exception:
                logger.exception("Fallo stop_bot(%s) — continuo igual.", bot_id)
