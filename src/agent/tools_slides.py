"""
Tools de control del deck de presentación via Playwright MCP.

El deck vive como ruta adicional del mismo `portal-partners` (`/deck`)
y se controla con el mismo Playwright MCP usando teclas o evaluación JS.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from langchain_core.tools import tool

from src.agent.tools_portal import _mcp_call
from src.config.settings import settings

if TYPE_CHECKING:
    from src.agent.tools import HandoffToolRuntime

logger = logging.getLogger(__name__)


def build_slides_tools(runtime: "HandoffToolRuntime") -> list:
    """Construye las tools de control del deck vinculadas a la sesión."""

    @tool
    async def slides_open() -> dict:
        """Abre el deck de presentación en el navegador compartido.

        Llamar una vez al inicio del paso "Explicación de plataforma"
        antes de avanzar diapositivas.
        """
        logger.info("slides_open (session=%s)", runtime.session_id)
        return await _mcp_call("browser_navigate", {"url": settings.deck_url})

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
        """Salta directamente a la diapositiva número `index` (1-indexed).

        Args:
            index: Número de diapositiva (empieza en 1).
        """
        if index < 1:
            return {"status": "error", "message": "index debe ser >= 1"}
        logger.info("slides_goto → %s (session=%s)", index, runtime.session_id)
        # La mayoría de libs de slides responden a ?slide=N o #/N
        url = f"{settings.deck_url}#/{index - 1}"
        return await _mcp_call("browser_navigate", {"url": url})

    return [slides_open, slides_next, slides_previous, slides_goto]
