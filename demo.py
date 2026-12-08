"""Demostración de dos turnos con mismo thread_id y traza real exportable."""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from agent import build_graph
from main import run_turn
from settings import load_settings
from trace_utils import save_trace


async def main() -> None:
    p = argparse.ArgumentParser(description="Demo multi-paso y memoria del agente")
    p.add_argument("--thread-id", default="demo-e5", help="Usar uno nuevo para demostraciones independientes")
    p.add_argument("--output", type=Path, default=Path("examples/traza_real.json"))
    args = p.parse_args()
    settings = load_settings()
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    turns = []
    questions = [
        "¿Cuántos pedidos hizo Ana García y cuál fue el importe total? Buscá los datos, no supongas el ID.",
        "¿Y cuál fue su último pedido y en qué estado está?",
    ]
    async with AsyncSqliteSaver.from_conn_string(str(settings.db_path)) as saver:
        graph = build_graph(settings, saver)
        for i, question in enumerate(questions, start=1):
            print(f"\n=== TURNO {i} | thread_id={args.thread_id} ===")
            print("Usuario:", question)
            answer, events = await run_turn(graph, question, args.thread_id, settings.recursion_limit, settings.max_messages)
            print("Agente:", answer)
            turns.append({"pregunta": question, "eventos": events})
    save_trace(args.thread_id, turns, args.output)
    print("\nTraza REAL guardada en:", args.output)
    print("Verificá que la traza muestre dos llamadas de herramienta antes de incluirla en Git.")


if __name__ == "__main__":
    asyncio.run(main())
