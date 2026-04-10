"""
Carga de contexto inicial para una sesión de Handoff.

Consulta stores + meetings y formatea un string legible
que se inyecta en el prompt del agente como {store_context}.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.agent.tools import HandoffToolRuntime


def load_session_context(runtime: "HandoffToolRuntime") -> dict:
    """Carga datos del aliado y reunión, retorna contexto formateado.

    Returns:
        dict con keys: store_data, meeting_data, formatted_context.
    """
    store = runtime._query_store()
    meeting = runtime._query_meeting()

    if not store:
        return {
            "store_data": None,
            "meeting_data": None,
            "formatted_context": f"Aliado {runtime.store_id} no encontrado en la base de datos.",
        }

    lines = [
        "== Datos del Aliado ==",
        f"Tienda: {store['store_name']} ({store['store_id']})",
        f"Propietario: {store.get('owner_name', 'N/A')}",
        f"Ciudad: {store.get('city', 'N/A')} | Categoria: {store.get('category', 'N/A')}",
        f"Direccion: {store.get('address', 'N/A')}",
        f"Telefono: {store.get('phone', 'N/A')} | Email: {store.get('email', 'N/A')}",
        f"Anos operando: {store.get('years_operating', 'N/A')}",
        "",
        "== Estado de Onboarding ==",
        f"Status: {store.get('onboarding_status', 'N/A')}",
        f"Acceso RappiAliados: {'Si' if store.get('has_rappialiados_access') else 'No'}",
        f"Acceso Portal Partners: {'Si' if store.get('has_portal_partners_access') else 'No'}",
        f"Listo para handoff: {'Si' if store.get('is_ready_for_handoff') else 'No'}",
        "",
        "== Datos Comerciales ==",
        f"Comision: {store.get('commission_rate_pct', 'N/A')}%",
        f"Pedidos promedio/mes: {store.get('monthly_orders_avg', 'N/A')}",
        f"Ticket promedio USD: {store.get('average_ticket_usd', 'N/A')}",
        f"Metodos de pago: {store.get('payment_methods', 'N/A')}",
        f"Horario: {store.get('schedule_open', 'N/A')} - {store.get('schedule_close', 'N/A')}",
        f"Dias: {store.get('schedule_days', 'N/A')}",
        f"Items en menu: {store.get('menu_items_count', 'N/A')}",
        f"Canal de soporte: {store.get('support_channel', 'N/A')}",
    ]

    if store.get("notes"):
        lines.append(f"Notas: {store['notes']}")

    if meeting:
        lines += [
            "",
            "== Reunion Actual ==",
            f"ID: {meeting['meeting_id']}",
            f"Fecha: {meeting.get('scheduled_at', 'N/A')}",
            f"Link: {meeting.get('meeting_link', 'N/A')}",
            f"Estado: {meeting.get('status', 'N/A')}",
        ]

    return {
        "store_data": store,
        "meeting_data": meeting,
        "formatted_context": "\n".join(lines),
    }


def generate_session_context(runtime: "HandoffToolRuntime") -> dict:
    """Alias para cargar contexto antes de disparar el agente (scheduler, API, etc.)."""
    return load_session_context(runtime)
