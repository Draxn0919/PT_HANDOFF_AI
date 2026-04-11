"""
Tools de navegación del Portal Partners via Playwright MCP.

El agente puede navegar las secciones del mockup `portal-partners` que
corre en el contenedor del mismo nombre. Las acciones se delegan a un
servidor Playwright MCP (servicio `playwright-mcp` en docker-compose).

Si el MCP no está disponible, las tools degradan a modo log-only y
retornan `status=pending` sin bloquear la sesión.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import httpx
from langchain_core.tools import tool

from src.config.settings import settings

if TYPE_CHECKING:
    from src.agent.tools import HandoffToolRuntime

logger = logging.getLogger(__name__)

# Mapeo de secciones lógicas → rutas reales del portal
# Referencia: portal-partners/src/App.tsx
_SECTION_TO_PATH = {
    "dashboard": "/dashboard",
    "catalog": "/catalog",
    "payments": "/payments",
    "disputes": "/disputes",
    "schedules": "/schedules",
    "schedule": "/schedules",  # alias común
    "support": "/support",
}


async def _mcp_call(method: str, params: dict) -> dict:
    """Llama a una tool del Playwright MCP server vía JSON-RPC sobre HTTP.

    Degradación graceful: si el MCP no responde, loguea y retorna
    un dict con `status=pending` para que la sesión continúe.
    """
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": method, "arguments": params},
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"{settings.playwright_mcp_url}/mcp",
                json=payload,
                headers={"Accept": "application/json, text/event-stream"},
            )
            resp.raise_for_status()
            data = resp.json()
        return {"status": "ok", "result": data.get("result")}
    except Exception as exc:
        logger.warning(
            "Playwright MCP call fallo (%s): %s — degradando a log-only.",
            method,
            exc,
        )
        return {"status": "pending", "reason": str(exc), "method": method, "params": params}


def build_portal_tools(runtime: "HandoffToolRuntime") -> list:
    """Construye las tools de navegación vinculadas a una sesión.

    El runtime se captura en las closures para que las tools puedan
    asociar sus acciones con el session_id activo sin recibirlo como arg.
    """

    @tool
    async def portal_navigate_section(section: str) -> dict:
        """Navega el Portal Partners a una sección concreta.

        Args:
            section: dashboard | catalog | payments | disputes | schedules | support
        """
        path = _SECTION_TO_PATH.get(section.lower().strip())
        if not path:
            return {
                "status": "error",
                "message": f"sección '{section}' inválida. Opciones: {list(_SECTION_TO_PATH)}",
            }

        url = f"{settings.portal_base_url}{path}"
        logger.info(
            "portal_navigate_section → %s (session=%s)",
            url,
            runtime.session_id,
        )
        result = await _mcp_call("browser_navigate", {"url": url})
        result["section"] = section
        result["url"] = url
        return result

    @tool
    async def portal_click(selector: str) -> dict:
        """Hace click en un elemento del Portal Partners.

        Args:
            selector: CSS selector o texto visible (Playwright acepta ambos).
        """
        logger.info(
            "portal_click → %s (session=%s)",
            selector,
            runtime.session_id,
        )
        return await _mcp_call("browser_click", {"selector": selector})

    @tool
    async def portal_highlight(selector: str) -> dict:
        """Resalta visualmente un elemento del Portal Partners (scroll + borde).

        Útil para señalar algo al aliado mientras se explica una sección.

        Args:
            selector: CSS selector del elemento a destacar.
        """
        script = (
            "(sel) => {"
            "  const el = document.querySelector(sel);"
            "  if (!el) return false;"
            "  el.scrollIntoView({behavior:'smooth', block:'center'});"
            "  el.style.outline = '3px solid #ff6b00';"
            "  el.style.transition = 'outline 0.3s';"
            "  return true;"
            "}"
        )
        logger.info(
            "portal_highlight → %s (session=%s)",
            selector,
            runtime.session_id,
        )
        return await _mcp_call(
            "browser_evaluate",
            {"function": script, "arg": selector},
        )

    @tool
    async def portal_screenshot() -> dict:
        """Toma un screenshot del Portal Partners en su estado actual.

        Útil para adjuntar al transcript de la sesión como evidencia visual.
        """
        logger.info("portal_screenshot (session=%s)", runtime.session_id)
        return await _mcp_call("browser_take_screenshot", {})

    return [
        portal_navigate_section,
        portal_click,
        portal_highlight,
        portal_screenshot,
    ]
