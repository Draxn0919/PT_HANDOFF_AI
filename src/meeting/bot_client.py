"""
Cliente para Recall.ai — crea bots que joinean un Google Meet y
exponen audio real-time bidireccional via WebSocket.

Docs: https://docs.recall.ai/docs/real-time-websocket-endpoints
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import httpx

from src.config.settings import settings

logger = logging.getLogger(__name__)


@dataclass
class BotHandle:
    """Handle mínimo que necesita el pipeline para operar el bot."""

    bot_id: str
    ws_url: str
    meeting_url: str


class RecallBotClient:
    """Cliente HTTP sobre la API de Recall.ai.

    Usa `httpx.AsyncClient` con el token configurado en settings.
    """

    def __init__(self) -> None:
        if not settings.recall_api_key:
            raise ValueError(
                "RECALL_API_KEY vacío — no se puede crear un bot. "
                "Conseguir API key en https://www.recall.ai/"
            )
        self._base_url = settings.recall_api_base_url.rstrip("/")
        self._headers = {
            "Authorization": f"Token {settings.recall_api_key}",
            "Content-Type": "application/json",
        }

    async def create_bot(self, meeting_url: str, bot_name: str | None = None) -> BotHandle:
        """Crea un bot y lo hace joinear la reunión.

        Retorna un `BotHandle` con el websocket URL para audio real-time.
        """
        payload = {
            "meeting_url": meeting_url,
            "bot_name": bot_name or settings.recall_bot_name,
            # Real-time audio: Recall empuja audio mezclado o por participante via WS.
            # Ver: docs.recall.ai/docs/real-time-websocket-endpoints
            "real_time_media": {
                "websocket_audio_destination_url": settings.recall_ws_public_url or None,
            },
            # Alternativa: "recording_config" con "realtime_endpoints" según versión de API.
            "recording_config": {
                "transcript": {
                    "provider": {"assembly_ai": None, "deepgram": None},
                },
            },
        }

        async with httpx.AsyncClient(timeout=30.0, headers=self._headers) as client:
            resp = await client.post(f"{self._base_url}/api/v1/bot/", json=payload)
            resp.raise_for_status()
            data = resp.json()

        bot_id = data["id"]
        # El WS URL puede venir en diferentes shapes según la versión de API.
        # Fallback: usamos el público configurado en settings.
        ws_url = (
            data.get("websocket_audio_destination_url")
            or data.get("ws_url")
            or settings.recall_ws_public_url
        )
        if not ws_url:
            raise RuntimeError(
                f"Recall no retornó ws_url para bot {bot_id} y no hay "
                "RECALL_WS_PUBLIC_URL configurado en settings."
            )

        logger.info("Recall bot creado: id=%s meeting=%s", bot_id, meeting_url)
        return BotHandle(bot_id=bot_id, ws_url=ws_url, meeting_url=meeting_url)

    async def stop_bot(self, bot_id: str) -> None:
        """Envía leave_call al bot — termina la sesión de forma limpia."""
        async with httpx.AsyncClient(timeout=30.0, headers=self._headers) as client:
            try:
                resp = await client.post(f"{self._base_url}/api/v1/bot/{bot_id}/leave_call/")
                resp.raise_for_status()
                logger.info("Recall bot %s salió del meeting.", bot_id)
            except Exception:
                logger.exception("Fallo stop_bot(%s) — continuo igual.", bot_id)
