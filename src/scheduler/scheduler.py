"""
Scheduler simple para Handoff.

Cada cierto tiempo (por defecto 30 minutos) se conecta a PostgreSQL,
busca reuniones que aún están en "scheduled" y que empiezan en los próximos
N minutos (por defecto 5), y para cada una carga el contexto del aliado
y arranca el agente.

La fecha y hora de la reunión están en la tabla `meetings`, columna `scheduled_at`
(ya viene armada por el ETL a partir del CSV).
"""

from __future__ import annotations

import asyncio
import logging
import sys
import time

from sqlalchemy import text

from src.agent.context_loader import generate_session_context
from src.agent.tools import HandoffToolRuntime
from src.config.settings import settings
from src.db.connection import get_engine
from src.runner.session_runner import run_session

logger = logging.getLogger(__name__)


def buscar_reuniones_que_empiezan_pronto():
    """
    Lee de la base las reuniones pendientes que empiezan "pronto".

    "Pronto" = entre ahora y ahora + X minutos (X lo pones en settings).
    """
    minutos = settings.scheduler_meeting_window_minutes
    motor = get_engine()

    # Texto SQL: f-string solo para el número de minutos (es un int del config)
    consulta = text(f"""
        SELECT meeting_id, store_id, scheduled_at, meeting_link
        FROM meetings
        WHERE status = 'scheduled'
          AND scheduled_at IS NOT NULL
          AND scheduled_at > NOW()
          AND scheduled_at <= NOW() + INTERVAL '{minutos} minutes'
        ORDER BY scheduled_at
    """)

    with motor.connect() as conexion:
        filas = conexion.execute(consulta).mappings().all()

    return [dict(f) for f in filas]


def marcar_reunion_como_en_curso(meeting_id: int) -> bool:
    """
    Pasa la reunión a 'in_progress'. Si ya la tomó otro proceso, no cambia nada.

    Devuelve True si esta ejecución pudo marcarla (entonces toca disparar el agente).
    """
    motor = get_engine()
    with motor.begin() as conexion:
        resultado = conexion.execute(
            text("""
                UPDATE meetings
                SET status = 'in_progress', started_at = NOW()
                WHERE meeting_id = :mid AND status = 'scheduled'
            """),
            {"mid": meeting_id},
        )
    return resultado.rowcount > 0


def volver_reunion_a_agendada(meeting_id: int) -> None:
    """Si falla el agente después de marcar, dejamos la reunión otra vez como scheduled."""
    motor = get_engine()
    with motor.begin() as conexion:
        conexion.execute(
            text("""
                UPDATE meetings
                SET status = 'scheduled', started_at = NULL
                WHERE meeting_id = :mid
            """),
            {"mid": meeting_id},
        )


def disparar_agente_para_reunion(store_id: str, meeting_id: int, meeting_link: str | None) -> None:
    """
    1) Valida que exista la tienda en la base.
    2) Invoca el runner asíncrono que arranca bot + pipeline de voz.
    """
    # Validación rápida: si el aliado no existe, ni pasamos por el runner.
    runtime = HandoffToolRuntime(store_id, meeting_id=meeting_id)
    contexto = generate_session_context(runtime)
    if not contexto.get("store_data"):
        logger.warning("No existe la tienda %s en la base; no se dispara el agente.", store_id)
        return

    if settings.handoff_scheduler_dry_run:
        logger.info("[dry-run] Contexto (recorte):\n%s", contexto.get("formatted_context", "")[:1500])

    if not meeting_link and not settings.handoff_scheduler_dry_run:
        logger.warning(
            "Reunión %s no tiene meeting_link; no se puede crear el bot de Recall.",
            meeting_id,
        )
        return

    asyncio.run(
        run_session(
            meeting_id=meeting_id,
            store_id=store_id,
            meeting_url=meeting_link or "",
        )
    )
    logger.info("Runner finalizado para store_id=%s meeting_id=%s", store_id, meeting_id)


def ejecutar_un_ciclo():
    """Una pasada: busca reuniones y procesa cada una."""
    reuniones = buscar_reuniones_que_empiezan_pronto()
    if not reuniones:
        logger.debug("No hay reuniones en la ventana de %s minutos.", settings.scheduler_meeting_window_minutes)
        return

    for reunion in reuniones:
        meeting_id = reunion["meeting_id"]
        store_id = reunion["store_id"]

        meeting_link = reunion.get("meeting_link")

        if settings.handoff_scheduler_dry_run:
            disparar_agente_para_reunion(store_id, meeting_id, meeting_link)
            continue

        if not marcar_reunion_como_en_curso(meeting_id):
            logger.info("Reunión %s ya fue tomada por otro proceso; salto.", meeting_id)
            continue

        try:
            disparar_agente_para_reunion(store_id, meeting_id, meeting_link)
        except Exception:
            logger.exception("Falló el agente para meeting_id=%s; revierto la reunión.", meeting_id)
            volver_reunion_a_agendada(meeting_id)
            raise


def ejecutar_scheduler():
    """
    Bucle infinito: espera X segundos (ej. 30 min), ejecuta un ciclo, y repite.
    """
    espera = settings.scheduler_poll_interval_seconds
    logger.info(
        "Scheduler: cada %s segundos reviso la base (ventana %s min, dry_run=%s).",
        espera,
        settings.scheduler_meeting_window_minutes,
        settings.handoff_scheduler_dry_run,
    )
    while True:
        try:
            ejecutar_un_ciclo()
        except Exception:
            logger.exception("Error en un ciclo del scheduler (sigo en el bucle).")
        time.sleep(espera)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        stream=sys.stdout,
    )
    ejecutar_scheduler()
