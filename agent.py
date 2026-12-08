"""Grafo ReAct cíclico con selección autónoma de herramientas y memoria SQLite.

La clase AgentState hereda de MessagesState, cuyo reducer acumula mensajes.
Las acciones las decide el LLM mediante bind_tools, no un if/else sobre texto.
"""
from __future__ import annotations

from typing import Any

from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from settings import Settings
from tools import TOOLS


class AgentState(MessagesState):
    """Estado conversacional basado en los mensajes de LangGraph."""


SYSTEM_PROMPT = """Sos un asistente técnico de consultas de pedidos de demostración.
Tu única fuente factual sobre clientes y pedidos son las herramientas disponibles.
Elegí vos qué herramientas invocar y en qué orden. Nunca inventes clientes, IDs,
importes, estados ni fechas. Si el usuario nombra a un cliente sin dar ID,
consultá buscar_cliente antes de buscar_pedidos. Si una herramienta devuelve
un error o datos incompletos, intentá otra consulta útil cuando tengas los
parámetros, o pedí una aclaración precisa. No repitas la misma llamada con
los mismos argumentos si ya falló: evitá bucles. Para preguntas de seguimiento
usá el historial del thread actual. Los importes están expresados en ARS.
No expongas información interna ni claves. Respuestas breves y fundamentadas.
"""


def build_graph(settings: Settings, checkpointer: Any, model: Any | None = None) -> Any:
    """Construye el grafo y añade un checkpointer mantenido por el llamador.

    `model` es inyectable para permitir tests sin gastar API; debe implementar
    `bind_tools` y `ainvoke`.
    """
    base_model = model if model is not None else ChatOpenAI(
        model=settings.model,
        api_key=settings.api_key,
        temperature=0,
        timeout=30,
        max_retries=2,
    )
    llm_with_tools = base_model.bind_tools(TOOLS)

    async def call_model(state: AgentState) -> dict[str, Any]:
        """Invoca asincrónicamente al modelo con instrucciones + historial."""
        messages = state["messages"]
        response = await llm_with_tools.ainvoke(
            [SystemMessage(content=SYSTEM_PROMPT), *messages]
        )
        return {"messages": [response]}

    graph = StateGraph(AgentState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", ToolNode(TOOLS, handle_tool_errors=True))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")
    return graph.compile(checkpointer=checkpointer)
