"""
Tools de control del deck de presentación.

`slides_open` publica el estado "deck" en el view-state server (para que el
bot comparta el deck en el meet). Las tools de navegación dentro del deck
(next/prev/goto) operan contra el browser headless del Playwright MCP —
que no es lo que el aliado ve — así que solo tienen sentido si el deck
soporta navegación remota. MVP: dispararlas igual; si el MCP falla el
prompt avisará al aliado y continuará.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from langchain_core.tools import tool

from src.agent.tools_portal import _mcp_call, _publish_view_state
from src.config.settings import settings

if TYPE_CHECKING:
    from src.agent.tools import HandoffToolRuntime

logger = logging.getLogger(__name__)


def build_slides_tools(runtime: "HandoffToolRuntime") -> list:
    """Construye las tools de control del deck vinculadas a la sesión."""

    @tool
    async def slides_open() -> dict:
        """Muestra el deck de presentación al aliado en la pantalla compartida.

        Llamar UNA VEZ al inicio del paso "Explicación de plataforma".
        """
        deck_url = settings.deck_url_public or settings.deck_url
        logger.info("slides_open → %s (session=%s)", deck_url, runtime.session_id)
        pub = await _publish_view_state(
            runtime.session_id,
            {"kind": "deck", "url": deck_url},
        )
        # También navegamos el MCP para habilitar next/prev via keystroke.
        mcp = await _mcp_call("browser_navigate", {"url": deck_url})
        return {
            "status": "ok" if pub.get("status") == "ok" else "error",
            "visible_to_partner": pub.get("status") == "ok",
            "mcp_status": mcp.get("status"),
            "url": deck_url,
        }

    @tool
    async def slides_next() -> dict:
        """Avanza a la siguiente diapositiva del deck."""
        logger.info("slides_next (session=%s)", runtime.session_id)
        return await _mcp_call("browser_press_key", {"key": "ArrowRight"})

    @tool
    async def slides_previous() -> dict:
        """Retrocede a la diapositiva anterior del deck."""
        logger.info("slides_previous (session=%s)", runtime.session_id)
        return await _mcp_call("browser_press_key", {"key": "ArrowLeft"})

    @tool
    async def slides_goto(index: int) -> dict:
        """Salta a la diapositiva número `index` (1-indexed).

        Args:
            index: Número de diapositiva (empieza en 1).
        """
        if index < 1:
            return {"status": "error", "message": "index debe ser >= 1"}
        logger.info("slides_goto → %s (session=%s)", index, runtime.session_id)
        deck_url = settings.deck_url_public or settings.deck_url
        url = f"{deck_url}#/{index - 1}"
        await _publish_view_state(runtime.session_id, {"kind": "deck", "url": url})
        return await _mcp_call("browser_navigate", {"url": url})

    return [slides_open, slides_next, slides_previous, slides_goto]
