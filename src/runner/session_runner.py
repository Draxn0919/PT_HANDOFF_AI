"""
Runner por sesión — entrypoint que el scheduler invoca cuando toca
arrancar un handoff en vivo.

Orquesta, en orden:
    1. Tracing (LangSmith)
    2. HandoffToolRuntime + SessionManager.start_session()  →  session_id
    3. Tools del entorno visual (portal + slides) sobre el mismo runtime
    4. Grafo LangGraph con esas tools extra
    5. Bot de Recall.ai entrando a la reunión
    6. Pipeline de voz (STT ↔ agente ↔ TTS) contra el WS del bot
    7. Cierre — stop_bot + SessionManager.end_session(transcript, outcome)

En modo `HANDOFF_SCHEDULER_DRY_RUN=true` se saltan los pasos 5-6 y
solo se carga contexto (útil para smoke tests sin API keys de Recall/EL).
"""

from __future__ import annotations

import asyncio
import logging

from src.agent.handoff_agent import create_handoff_agent
from src.agent.session_manager import SessionManager
from src.agent.tools import HandoffToolRuntime
from src.agent.tools_portal import build_portal_tools
from src.agent.tools_slides import build_slides_tools
from src.config.settings import settings
from src.meeting.bot_client import RecallBotClient
from src.meeting.pipeline import run_pipeline, start_ws
from src.observability.langsmith_setup import setup_tracing

logger = logging.getLogger(__name__)


async def run_session(
    meeting_id: int,
    store_id: str,
    meeting_url: str,
) -> None:
    """Corre una sesión de handoff completa para una reunión concreta."""
    # 1. Tracing inicial (sin session_id todavía)
    setup_tracing(store_id=store_id, meeting_id=meeting_id)

    # 2. Runtime + sesión en DB
    runtime = HandoffToolRuntime(store_id, meeting_id=meeting_id)
    manager = SessionManager(runtime)
    session_info = manager.start_session()

    if not session_info.get("session_id"):
        logger.warning(
            "No se pudo iniciar sesión para %s/meeting=%s — abortando runner.",
            store_id,
            meeting_id,
        )
        return

    # 3. Re-setup de tracing ahora que tenemos session_id
    trace_config = setup_tracing(
        session_id=runtime.session_id,
        store_id=store_id,
        meeting_id=meeting_id,
    )

    # 4. Tools del entorno visual atadas a ESTE runtime
    portal_tools = build_portal_tools(runtime)
    slides_tools = build_slides_tools(runtime)

    # 5. Grafo LangGraph (reutiliza runtime + session_info ya creados)
    graph, _ = create_handoff_agent(
        store_id=store_id,
        meeting_id=meeting_id,
        extra_tools=portal_tools + slides_tools,
        runtime=runtime,
        session_info=session_info,
    )

    # Dry-run: no creamos bot ni abrimos WS — solo validamos wiring.
    if settings.handoff_scheduler_dry_run:
        logger.info(
            "[dry-run] Runner listo para %s/meeting=%s — no se crea bot.",
            store_id,
            meeting_id,
        )
        manager.end_session(checklist={}, transcript=[], outcome="dry_run")
        return

    # 6. Server unificado — WS de Recall en `/` + HTTP view-state en
    #    `/view/{session_id}`. Ambos viajan por el mismo tunnel público
    #    (RECALL_WS_PUBLIC_URL) para que la /mirror de Vercel haga polling
    #    y Recall abra el WS sin necesitar un segundo tunnel.
    inbound_queue: asyncio.Queue = asyncio.Queue()
    server_handle = await start_ws(inbound_queue)

    # 7. Bot de Recall entra al meeting apuntando a nuestro WS público
    bot_client = RecallBotClient()
    bot_handle = None
    outcome = "completed"
    transcript: list[dict] = []
    try:
        bot_handle = await bot_client.create_bot(
            meeting_url=meeting_url,
            bot_name=settings.recall_bot_name,
            session_id=runtime.session_id,
        )
        result = await run_pipeline(
            graph=graph,
            runtime=runtime,
            server_handle=server_handle,
            trace_config=trace_config,
            bot_client=bot_client,
            bot_id=bot_handle.bot_id,
        )
        outcome = result.outcome
        transcript = result.transcript
    except Exception:
        logger.exception("Pipeline de voz falló para session=%s.", runtime.session_id)
        outcome = "escalated"
    finally:
        if bot_handle is not None:
            await bot_client.stop_bot(bot_handle.bot_id)
        manager.end_session(
            checklist={},
            transcript=transcript,
            outcome=outcome,
        )
        logger.info(
            "Runner terminado session=%s outcome=%s",
            runtime.session_id,
            outcome,
        )
