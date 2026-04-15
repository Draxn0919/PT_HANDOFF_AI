"""
Tools del agente Handoff AI con ToolRuntime.

El runtime encapsula el contexto de la sesión (store_id, meeting_id,
session_id, engine, s3) para que las tools no reciban IDs repetitivos.
Cada sesión crea su propio runtime y genera tools vinculadas a ese contexto.
"""

import json
import logging
from datetime import datetime, timezone

import boto3
from langchain_core.tools import tool
from sqlalchemy import text

from src.db.connection import get_engine
from src.config.settings import settings

logger = logging.getLogger(__name__)

# ── Constantes de validación ────────────────────────────
_EDITABLE_FIELDS = {
    "phone", "email", "address", "schedule_open", "schedule_close",
    "schedule_days", "payment_methods", "menu_items_count",
    "support_channel", "notes",
}
_JSONB_FIELDS = {"schedule_days", "payment_methods"}
_VALID_ONBOARDING_STATUS = {"pendiente", "en_proceso", "completado"}
_VALID_MEETING_STATUS = {"scheduled", "in_progress", "completed", "cancelled", "no_show"}
_VALID_PORTAL_SECTIONS = {"dashboard", "catalog", "payments", "disputes", "schedule", "support"}


class HandoffToolRuntime:
    """Contexto de ejecución para una sesión de Handoff.

    Se instancia una vez al inicio de la sesión con el store_id.
    Todos los tools generados por `get_tools()` capturan este runtime
    y operan sobre la misma sesión sin necesidad de pasar IDs.
    """

    def __init__(self, store_id: str, meeting_id: int | None = None):
        self.store_id = store_id
        self._pinned_meeting_id: int | None = meeting_id
        self.meeting_id: int | None = meeting_id
        self.session_id: str | None = None
        self.engine = get_engine()
        self.s3 = boto3.client(
            "s3",
            endpoint_url=settings.aws_endpoint_url,
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
        )

    # ── Helpers internos (no son tools) ─────────────────

    def _query_store(self) -> dict | None:
        with self.engine.connect() as conn:
            row = conn.execute(
                text("SELECT * FROM stores WHERE store_id = :sid"),
                {"sid": self.store_id},
            ).mappings().first()
        return dict(row) if row else None

    def _query_meeting(self) -> dict | None:
        with self.engine.connect() as conn:
            if self._pinned_meeting_id is not None:
                row = conn.execute(
                    text("""
                        SELECT * FROM meetings
                        WHERE meeting_id = :mid AND store_id = :sid
                    """),
                    {"mid": self._pinned_meeting_id, "sid": self.store_id},
                ).mappings().first()
            else:
                row = conn.execute(
                    text("""
                        SELECT * FROM meetings
                        WHERE store_id = :sid
                        ORDER BY scheduled_at DESC NULLS LAST LIMIT 1
                    """),
                    {"sid": self.store_id},
                ).mappings().first()
        if row:
            self.meeting_id = row["meeting_id"]
            return dict(row)
        return None

    # ── Generador de tools vinculadas al runtime ────────

    def get_tools(self) -> list:
        runtime = self  # captura para las closures

        @tool
        def get_store_info() -> dict:
            """Obtiene toda la información del aliado actual desde PostgreSQL."""
            data = runtime._query_store()
            if not data:
                return {"error": f"Aliado {runtime.store_id} no encontrado"}
            for field in _JSONB_FIELDS:
                val = data.get(field)
                if isinstance(val, str):
                    try:
                        data[field] = json.loads(val)
                    except json.JSONDecodeError:
                        pass
            return data

        @tool
        def update_store_field(field: str, value: str) -> str:
            """Actualiza un campo del aliado actual.

            Campos permitidos: phone, email, address, schedule_open,
            schedule_close, schedule_days, payment_methods,
            menu_items_count, support_channel, notes.

            Args:
                field: Nombre del campo a actualizar.
                value: Nuevo valor (para JSONB pasar JSON válido).
            """
            if field not in _EDITABLE_FIELDS:
                return f"Error: campo '{field}' no es editable. Permitidos: {_EDITABLE_FIELDS}"

            if field in _JSONB_FIELDS:
                try:
                    parsed = json.loads(value)
                    db_value = json.dumps(parsed)
                except json.JSONDecodeError:
                    return f"Error: valor para '{field}' debe ser JSON válido"
            else:
                db_value = value

            with runtime.engine.begin() as conn:
                result = conn.execute(
                    text(f"UPDATE stores SET {field} = :val, updated_at = NOW() WHERE store_id = :sid"),
                    {"val": db_value, "sid": runtime.store_id},
                )
            if result.rowcount == 0:
                return f"Error: aliado {runtime.store_id} no encontrado"
            return f"'{field}' actualizado a '{value}' para {runtime.store_id}"

        @tool
        def update_onboarding_status(status: str) -> str:
            """Actualiza el estado de onboarding del aliado actual.

            Args:
                status: Nuevo estado (pendiente | en_proceso | completado).
            """
            if status not in _VALID_ONBOARDING_STATUS:
                return f"Error: status debe ser uno de {_VALID_ONBOARDING_STATUS}"

            with runtime.engine.begin() as conn:
                conn.execute(
                    text("UPDATE stores SET onboarding_status = :st, updated_at = NOW() WHERE store_id = :sid"),
                    {"st": status, "sid": runtime.store_id},
                )
            return f"Onboarding de {runtime.store_id} → '{status}'"

        @tool
        def get_meeting_info() -> dict:
            """Obtiene la reunión más reciente del aliado actual."""
            data = runtime._query_meeting()
            if not data:
                return {"error": f"No hay reuniones para {runtime.store_id}"}
            return data

        @tool
        def update_meeting_status(status: str) -> str:
            """Actualiza el estado de la reunión actual.

            Args:
                status: Nuevo estado (scheduled | in_progress | completed | cancelled | no_show).
            """
            if status not in _VALID_MEETING_STATUS:
                return f"Error: status debe ser uno de {_VALID_MEETING_STATUS}"
            if not runtime.meeting_id:
                return "Error: no hay reunión asociada a esta sesión"

            extra = ""
            if status == "in_progress":
                extra = ", started_at = NOW()"
            elif status == "completed":
                extra = ", ended_at = NOW(), duration_minutes = EXTRACT(EPOCH FROM (NOW() - started_at))::int / 60"

            with runtime.engine.begin() as conn:
                conn.execute(
                    text(f"UPDATE meetings SET status = :st{extra} WHERE meeting_id = :mid"),
                    {"st": status, "mid": runtime.meeting_id},
                )
            return f"Meeting {runtime.meeting_id} → '{status}'"

        @tool
        def create_handoff_session() -> str:
            """Crea un nuevo registro de sesión de handoff para el aliado actual.

            Returns:
                UUID de la sesión creada.
            """
            with runtime.engine.begin() as conn:
                row = conn.execute(
                    text("""
                        INSERT INTO handoff_sessions (store_id, meeting_id, checklist_progress)
                        VALUES (:sid, :mid, :checklist)
                        RETURNING session_id
                    """),
                    {
                        "sid": runtime.store_id,
                        "mid": runtime.meeting_id,
                        "checklist": json.dumps({}),
                    },
                ).first()

            runtime.session_id = str(row[0])
            logger.info("Sesión creada: %s para %s", runtime.session_id, runtime.store_id)
            return runtime.session_id

        @tool
        def update_handoff_session(checklist_progress: dict, outcome: str = "", transcript_s3_key: str = "") -> str:
            """Actualiza el progreso y/o resultado de la sesión de handoff actual.

            Args:
                checklist_progress: Estado del checklist ({paso: bool}).
                outcome: Resultado final (completed | abandoned | escalated). Vacío si no terminó.
                transcript_s3_key: Key S3 del transcript. Vacío si no se guardó aún.
            """
            if not runtime.session_id:
                return "Error: no hay sesión activa"

            sets = ["checklist_progress = :checklist"]
            params: dict = {
                "sid": runtime.session_id,
                "checklist": json.dumps(checklist_progress),
            }

            if outcome:
                sets.append("outcome = :outcome")
                sets.append("ended_at = NOW()")
                params["outcome"] = outcome

            if transcript_s3_key:
                sets.append("transcript_s3_key = :tkey")
                params["tkey"] = transcript_s3_key

            with runtime.engine.begin() as conn:
                conn.execute(
                    text(f"UPDATE handoff_sessions SET {', '.join(sets)} WHERE session_id = CAST(:sid AS uuid)"),
                    params,
                )
            return f"Sesión {runtime.session_id} actualizada"

        @tool
        def save_session_transcript(transcript: list[dict]) -> str:
            """Sube el transcript de la sesión actual a S3/LocalStack.

            Args:
                transcript: Lista de mensajes [{role, content, timestamp}].

            Returns:
                URI de S3 donde se guardó.
            """
            if not runtime.session_id:
                return "Error: no hay sesión activa"

            key = f"sessions/{runtime.store_id}/{runtime.session_id}.json"
            bucket = "rappi-handoff-sessions"
            body = json.dumps(transcript, ensure_ascii=False, indent=2)

            runtime.s3.put_object(Bucket=bucket, Key=key, Body=body.encode("utf-8"))

            uri = f"s3://{bucket}/{key}"
            logger.info("Transcript guardado en %s", uri)
            return uri

        @tool
        def navigate_portal(section: str) -> dict:
            """Navega a una sección del Portal Partners en la pantalla del aliado.

            Args:
                section: Sección a mostrar (dashboard | catalog | payments | disputes | schedule | support).
            """
            if section not in _VALID_PORTAL_SECTIONS:
                return {"error": f"Sección inválida. Opciones: {_VALID_PORTAL_SECTIONS}"}

            logger.info("Portal Partners → %s", section)
            return {"action": "navigate", "section": section}

        return [
            get_store_info,
            update_store_field,
            update_onboarding_status,
            get_meeting_info,
            update_meeting_status,
            create_handoff_session,
            update_handoff_session,
            save_session_transcript,
            navigate_portal,
        ]
