"""
Agente de Handoff AI con LangGraph.

Implementa un grafo ReAct (agent → tools → agent) usando
ChatAnthropic + HandoffToolRuntime + SessionManager.
"""

import logging
from typing import Annotated, TypedDict

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AnyMessage, SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from src.agent.prompts import HANDOFF_PROMPT
from src.agent.session_manager import SessionManager
from src.agent.tools import HandoffToolRuntime

logger = logging.getLogger(__name__)


# ── Estado del grafo ─────────────────────────────────────
class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]


# ── Fábrica del agente ───────────────────────────────────
def create_handoff_agent(
    store_id: str,
    meeting_id: int | None = None,
    extra_tools: list | None = None,
    runtime: HandoffToolRuntime | None = None,
    session_info: dict | None = None,
):
    """Crea el grafo del agente y arranca la sesión.

    Args:
        store_id: Aliado a atender.
        meeting_id: Si se indica (p. ej. scheduler), fija la reunión concreta;
            si no, se usa la reunión más reciente del aliado.
        extra_tools: Tools adicionales (p. ej. portal_* o slides_*) que se
            combinan con las del runtime antes de hacer bind al LLM.
        runtime: Runtime ya creado por el runner. Si viene, no se crea otro
            — las tools `extra_tools` deben estar atadas a este mismo runtime.
        session_info: Resultado de `SessionManager.start_session()` ya
            ejecutado por el runner. Si viene, no se vuelve a arrancar sesión.

    Returns:
        (graph, manager) — el grafo compilado y el SessionManager
        para poder cerrar la sesión al final.
    """
    # 1. Runtime + SessionManager
    if runtime is None:
        runtime = HandoffToolRuntime(store_id, meeting_id=meeting_id)
    manager = SessionManager(runtime)

    if session_info is None:
        session_info = manager.start_session()

    if not session_info.get("session_id"):
        raise ValueError(
            f"No se pudo iniciar sesión para {store_id}: "
            f"{session_info.get('formatted_context', 'aliado no encontrado')}"
        )

    # 2. Prompt con contexto del aliado
    system_prompt = HANDOFF_PROMPT.format(
        store_context=session_info["formatted_context"],
        commission_rate_pct=session_info["store_data"].get("commission_rate_pct", "N/A"),
    )

    # 3. LLM + tools del runtime (+ extras opcionales)
    tools = list(runtime.get_tools())
    if extra_tools:
        tools.extend(extra_tools)
    llm = ChatAnthropic(model="claude-sonnet-4-20250514", temperature=0)
    llm_with_tools = llm.bind_tools(tools)

    # 4. Nodos del grafo
    def agent_node(state: AgentState) -> dict:
        messages = state["messages"]
        # Inyectar system prompt si es el primer turno
        if not any(isinstance(m, SystemMessage) for m in messages):
            messages = [SystemMessage(content=system_prompt)] + messages
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    tool_node = ToolNode(tools)

    def should_continue(state: AgentState) -> str:
        last = state["messages"][-1]
        if hasattr(last, "tool_calls") and last.tool_calls:
            return "tools"
        return END

    # 5. Construir grafo
    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    # Checkpointer en memoria: sin esto, el thread_id no persiste mensajes
    # entre turnos y el agente se repite como si fuera su primera intervención.
    compiled = graph.compile(checkpointer=InMemorySaver())

    logger.info(
        "Agente creado para %s | session=%s",
        store_id,
        runtime.session_id,
    )

    return compiled, manager
