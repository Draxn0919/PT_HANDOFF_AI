"""
Gestión del ciclo de vida de una sesión de Handoff.

Orquesta inicio y cierre de sesión, delegando operaciones
atómicas al HandoffToolRuntime y context_loader.
"""

import json
import logging
from datetime import datetime, timezone

from sqlalchemy import text

from src.agent.tools import HandoffToolRuntime
from src.agent.context_loader import load_session_context

logger = logging.getLogger(__name__)


class SessionManager:
    """Orquesta el inicio y cierre de una sesión de handoff."""

    def __init__(self, runtime: HandoffToolRuntime):
        self.runtime = runtime

    def start_session(self) -> dict:
        """Inicia una sesión de handoff.

        1. Carga contexto del aliado (store + meeting).
        2. Crea registro en handoff_sessions.
        3. Marca meeting como in_progress.
        4. Marca onboarding como en_proceso.

        Returns:
            dict con session_id, store_data, meeting_data, formatted_context.
        """
        ctx = load_session_context(self.runtime)

        if not ctx["store_data"]:
            return ctx

        # Crear sesión en DB
        with self.runtime.engine.begin() as conn:
            row = conn.execute(
                text("""
                    INSERT INTO handoff_sessions (store_id, meeting_id, checklist_progress)
                    VALUES (:sid, :mid, :checklist)
                    RETURNING session_id
                """),
                {
                    "sid": self.runtime.store_id,
                    "mid": self.runtime.meeting_id,
                    "checklist": json.dumps({}),
                },
            ).first()
            self.runtime.session_id = str(row[0])

        # Actualizar meeting → in_progress
        if self.runtime.meeting_id:
            with self.runtime.engine.begin() as conn:
                conn.execute(
                    text("""
                        UPDATE meetings
                        SET status = 'in_progress', started_at = NOW()
                        WHERE meeting_id = :mid
                    """),
                    {"mid": self.runtime.meeting_id},
                )

        # Actualizar onboarding → en_proceso
        with self.runtime.engine.begin() as conn:
            conn.execute(
                text("""
                    UPDATE stores
                    SET onboarding_status = 'en_proceso', updated_at = NOW()
                    WHERE store_id = :sid
                """),
                {"sid": self.runtime.store_id},
            )

        logger.info(
            "Sesion iniciada: %s para aliado %s",
            self.runtime.session_id,
            self.runtime.store_id,
        )

        return {
            "session_id": self.runtime.session_id,
            "store_data": ctx["store_data"],
            "meeting_data": ctx["meeting_data"],
            "formatted_context": ctx["formatted_context"],
        }

    def end_session(
        self,
        checklist: dict,
        transcript: list[dict],
        outcome: str = "completed",
    ) -> dict:
        """Cierra la sesión de handoff.

        1. Sube transcript a S3.
        2. Actualiza handoff_sessions (outcome, transcript_s3_key, ended_at).
        3. Marca meeting como completed con duración.
        4. Si checklist completo, marca onboarding como completado.

        Returns:
            dict con session_id, outcome, s3_uri.
        """
        if not self.runtime.session_id:
            return {"error": "No hay sesion activa"}

        # 1. Subir transcript a S3
        key = f"sessions/{self.runtime.store_id}/{self.runtime.session_id}.json"
        bucket = "rappi-handoff-sessions"
        body = json.dumps(transcript, ensure_ascii=False, indent=2)
        self.runtime.s3.put_object(
            Bucket=bucket, Key=key, Body=body.encode("utf-8")
        )
        s3_uri = f"s3://{bucket}/{key}"

        # 2. Actualizar handoff_sessions
        with self.runtime.engine.begin() as conn:
            conn.execute(
                text("""
                    UPDATE handoff_sessions
                    SET outcome = :outcome,
                        checklist_progress = :checklist,
                        transcript_s3_key = :tkey,
                        ended_at = NOW()
                    WHERE session_id = CAST(:sid AS uuid)
                """),
                {
                    "outcome": outcome,
                    "checklist": json.dumps(checklist),
                    "tkey": key,
                    "sid": self.runtime.session_id,
                },
            )

        # 3. Cerrar meeting
        if self.runtime.meeting_id:
            with self.runtime.engine.begin() as conn:
                conn.execute(
                    text("""
                        UPDATE meetings
                        SET status = 'completed',
                            ended_at = NOW(),
                            duration_minutes = EXTRACT(EPOCH FROM (NOW() - started_at))::int / 60
                        WHERE meeting_id = :mid
                    """),
                    {"mid": self.runtime.meeting_id},
                )

        # 4. Si todos los pasos del checklist están completos → completado
        all_done = checklist and all(checklist.values())
        if all_done:
            with self.runtime.engine.begin() as conn:
                conn.execute(
                    text("""
                        UPDATE stores
                        SET onboarding_status = 'completado', updated_at = NOW()
                        WHERE store_id = :sid
                    """),
                    {"sid": self.runtime.store_id},
                )

        logger.info(
            "Sesion %s cerrada con outcome=%s",
            self.runtime.session_id,
            outcome,
        )

        return {
            "session_id": self.runtime.session_id,
            "outcome": outcome,
            "s3_uri": s3_uri,
            "onboarding_completed": all_done,
        }
