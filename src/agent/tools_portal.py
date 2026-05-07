"""
Tools de navegación del Portal Partners via Playwright MCP.

El servidor Playwright MCP corre como servicio HTTP en docker
(`playwright-mcp:8931`) con flags `--port 8931 --host 0.0.0.0`. Usamos
el transporte *streamable HTTP* del SDK de MCP.

Importante (screenshare): las tools de Playwright controlan un browser
headless propio del MCP, distinto del que Recall renderiza como cámara
del bot. Para que lo que vea el aliado en el Meet siga al agente,
`publish_view` publica el estado visual en el view-state server y la
página `/mirror` del portal lo refleja vía polling (ver `view_server.py`).
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

import httpx
from langchain_core.tools import tool
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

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


def _mcp_endpoint() -> str:
    base = settings.playwright_mcp_url.rstrip("/")
    return f"{base}/mcp"


async def _mcp_call(method: str, params: dict) -> dict:
    """Llama a una tool del Playwright MCP server vía streamable HTTP.

    Retorna {status: ok|error, ...}. En caso de fallo retornamos error
    (no `pending` silencioso) para que el LLM lo detecte en el loop ReAct.
    """
    url = _mcp_endpoint()
    try:
        async with streamable_http_client(url) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                response = await session.call_tool(method, params)
                if getattr(response, "isError", False):
                    return {
                        "status": "error",
                        "reason": str(getattr(response, "content", "unknown")),
                        "method": method,
                    }
                return {"status": "ok", "method": method}
    except Exception as exc:
        logger.warning("Playwright MCP %s fallo: %s", method, exc)
        return {"status": "error", "reason": str(exc), "method": method}


async def _publish_view_state(session_id: str | None, payload: dict) -> dict:
    """POST al view-state server para actualizar lo que ve el aliado.

    Usa la URL interna del runner (`settings.view_state_internal_url`),
    no la pública — el runner y el view server viven en el mismo proceso.

    `session_id` puede llegar `None` si una tool se invoca antes de
    `SessionManager.start_session()` — devolvemos error en lugar de crashear.
    """
    if not session_id:
        return {"status": "error", "reason": "session_id no seteado", **payload}
    base = settings.view_state_internal_url.rstrip("/")
    url = f"{base}/view/{session_id}"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
        return {"status": "ok", **payload}
    except Exception as exc:
        logger.warning("publish_view POST fallo: %s", exc)
        return {"status": "error", "reason": str(exc), **payload}


def build_portal_tools(runtime: "HandoffToolRuntime") -> list:
    """Construye las tools de navegación vinculadas a una sesión.

    El runtime se captura en las closures para que las tools puedan
    asociar sus acciones con el session_id activo sin recibirlo como arg.
    """

    @tool
    async def portal_navigate_section(section: str) -> dict:
        """Navega el Portal Partners a una sección concreta Y la muestra al aliado.

        Cambia tanto el browser headless del MCP como la pantalla compartida
        del bot (vía publish_view). Úsala en los pasos 5-6 del flujo.

        Args:
            section: dashboard | catalog | payments | disputes | schedules | support
        """
        key = section.lower().strip()
        path = _SECTION_TO_PATH.get(key)
        if not path:
            return {
                "status": "error",
                "message": f"sección '{section}' inválida. Opciones: {list(_SECTION_TO_PATH)}",
            }

        portal_url = f"{settings.portal_base_url.rstrip('/')}{path}"
        logger.info("portal_navigate_section → %s (session=%s)", portal_url, runtime.session_id)

        # 1. Publicar en la pantalla compartida (lo que ve el aliado).
        pub = await _publish_view_state(
            runtime.session_id,
            {"kind": "portal", "section": key, "url": portal_url},
        )
        # 2. Además, navegar el browser headless del MCP para que
        #    portal_click/portal_highlight operen sobre la misma vista.
        mcp = await _mcp_call("browser_navigate", {"url": portal_url})

        return {
            "status": "ok" if pub.get("status") == "ok" else "error",
            "visible_to_partner": pub.get("status") == "ok",
            "mcp_status": mcp.get("status"),
            "section": key,
            "url": portal_url,
        }

    @tool
    async def portal_click(selector: str) -> dict:
        """Hace click en un elemento del Portal Partners (browser headless MCP).

        Args:
            selector: CSS selector o texto visible (Playwright acepta ambos).
        """
        logger.info("portal_click → %s (session=%s)", selector, runtime.session_id)
        return await _mcp_call("browser_click", {"selector": selector})

    @tool
    async def portal_highlight(selector: str) -> dict:
        """Resalta visualmente un elemento del Portal Partners (scroll + borde).

        Args:
            selector: CSS selector del elemento a destacar.
        """
        script = (
            "(sel) => {"
            "  const el = document.querySelector(sel);"
            "  if (!el) return false;"
            "  el.scrollIntoView({behavior:'smooth', block:'center'});"
            "  el.style.outline = '3px solid #ff6b00';"
            "  return true;"
            "}"
        )
        logger.info("portal_highlight → %s (session=%s)", selector, runtime.session_id)
        return await _mcp_call("browser_evaluate", {"function": script, "arg": selector})

    @tool
    async def portal_screenshot() -> dict:
        """Toma un screenshot del Portal Partners en su estado actual."""
        logger.info("portal_screenshot (session=%s)", runtime.session_id)
        return await _mcp_call("browser_take_screenshot", {})

    @tool
    async def publish_view(kind: str, section: str | None = None) -> dict:
        """Cambia lo que el aliado ve en la pantalla compartida del bot.

        Úsala cuando quieras que el aliado vea algo sin navegar el browser
        MCP. `portal_navigate_section` ya llama esto internamente.

        Args:
            kind: "portal" | "deck" | "blank"
            section: sólo si kind="portal". Una de: dashboard, catalog,
                payments, disputes, schedules, support.
        """
        k = kind.lower().strip()
        if k == "portal":
            if not section:
                return {"status": "error", "message": "section requerido cuando kind=portal"}
            path = _SECTION_TO_PATH.get(section.lower().strip())
            if not path:
                return {"status": "error", "message": f"sección inválida: {section}"}
            url = f"{settings.portal_base_url.rstrip('/')}{path}"
            payload: dict[str, Any] = {"kind": "portal", "section": section.lower(), "url": url}
        elif k == "deck":
            deck_url = settings.deck_url_public or settings.deck_url
            payload = {"kind": "deck", "url": deck_url}
        elif k == "blank":
            payload = {"kind": "blank", "url": "about:blank"}
        else:
            return {"status": "error", "message": f"kind inválido: {kind}. Use portal|deck|blank"}

        return await _publish_view_state(runtime.session_id, payload)

    return [
        portal_navigate_section,
        portal_click,
        portal_highlight,
        portal_screenshot,
        publish_view,
    ]
