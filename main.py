"""CLI asíncrona con SQLite persistente entre ejecuciones del proceso."""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from agent import build_graph
from settings import load_settings
from trace_utils import save_trace, serialize_message


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Agente ReAct de pedidos con memoria SQLite")
    p.add_argument("--thread-id", default="demo-102", help="ID para recuperar el mismo historial")
    p.add_argument("--question", required=True, help="Consulta del usuario")
    p.add_argument("--trace", type=Path, help="Guardar la traza real en un JSON")
    return p


async def run_turn(graph: Any, question: str, thread_id: str, limit: int, max_messages: int = 24) -> tuple[str, list[dict[str, Any]]]:
    """Ejecuta una vuelta conversacional sin codificar rutas de herramientas."""
    config = {"configurable": {"thread_id": thread_id}, "recursion_limit": limit}
    prior_state = await graph.aget_state(config)
    history = prior_state.values.get("messages", [])
    if len(history) >= max_messages:
        raise ValueError(
            f"El hilo tiene {len(history)} mensajes; límite MAX_MESSAGES={max_messages}. "
            "Iniciá un thread_id nuevo. En producción agregarías resumen/compresión de contexto."
        )
    before = {m.id for m in history if m.id}
    result = await graph.ainvoke({"messages": [HumanMessage(content=question)]}, config=config)
    messages = result["messages"]
    recent = [m for m in messages if not m.id or m.id not in before]
    for item in recent:
        record = serialize_message(item)
        if record["tipo"] == "llamada_herramienta":
            for c in record["llamadas"]:
                print(f"[agente → herramienta] {c['herramienta']}({c['argumentos']})")
        elif record["tipo"] == "herramienta_resultado":
            print(f"[herramienta → agente] {record['herramienta']}: {record['contenido']}")
    final = next((m.content for m in reversed(messages) if isinstance(m, AIMessage) and not m.tool_calls), "")
    return str(final), [serialize_message(m) for m in recent]


async def amain() -> None:
    args = parser().parse_args()
    settings = load_settings()
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    # Importante: SqliteSaver es síncrono. AsyncSqliteSaver permite graph.ainvoke().
    async with AsyncSqliteSaver.from_conn_string(str(settings.db_path)) as saver:
        graph = build_graph(settings, saver)
        answer, events = await run_turn(graph, args.question, args.thread_id, settings.recursion_limit, settings.max_messages)
        print("\nRespuesta:", answer)
        if args.trace:
            save_trace(args.thread_id, [{"pregunta": args.question, "eventos": events}], args.trace)
            print("Traza guardada en:", args.trace)


if __name__ == "__main__":
    asyncio.run(amain())
