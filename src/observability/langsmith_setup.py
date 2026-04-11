"""
Setup de LangSmith para trazas del agente.

LangChain/LangGraph leen estas env vars en el primer import,
así que hay que llamar a `setup_tracing` antes de crear el grafo.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field

from src.config.settings import settings

logger = logging.getLogger(__name__)


@dataclass
class SessionTraceConfig:
    """Config de tracing para una sesión concreta.

    Se pasa a `graph.ainvoke(config={"tags": ..., "metadata": ...})`.
    """

    tags: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


def setup_tracing(
    session_id: str | None = None,
    store_id: str | None = None,
    meeting_id: int | None = None,
) -> SessionTraceConfig:
    """Activa LangSmith y retorna la config de tags/metadata para esta sesión.

    Llamar al inicio del runner. Los valores pueden ser None si aún
    no se conocen (p. ej. antes de crear la sesión en DB).
    """
    if not settings.langsmith_api_key:
        logger.warning("LANGSMITH_API_KEY vacío — tracing deshabilitado.")
        os.environ["LANGCHAIN_TRACING_V2"] = "false"
        os.environ["LANGSMITH_TRACING"] = "false"
        return SessionTraceConfig()

    enabled = "true" if settings.langsmith_tracing else "false"
    # LangChain/LangGraph soportan dos juegos de env vars (legacy + nuevo).
    # Seteamos ambos para evitar sorpresas entre versiones.
    os.environ["LANGCHAIN_TRACING_V2"] = enabled
    os.environ["LANGSMITH_TRACING"] = enabled
    os.environ["LANGCHAIN_API_KEY"] = settings.langsmith_api_key
    os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key
    os.environ["LANGCHAIN_PROJECT"] = settings.langsmith_project
    os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project
    os.environ["LANGCHAIN_ENDPOINT"] = settings.langsmith_endpoint
    os.environ["LANGSMITH_ENDPOINT"] = settings.langsmith_endpoint

    tags: list[str] = []
    metadata: dict = {}
    if session_id:
        tags.append(f"session:{session_id}")
        metadata["session_id"] = session_id
    if store_id:
        tags.append(f"store:{store_id}")
        metadata["store_id"] = store_id
    if meeting_id is not None:
        tags.append(f"meeting:{meeting_id}")
        metadata["meeting_id"] = meeting_id

    logger.info(
        "LangSmith tracing → project=%s tags=%s",
        settings.langsmith_project,
        tags,
    )
    return SessionTraceConfig(tags=tags, metadata=metadata)
