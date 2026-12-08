"""Trazas auditables: mensajes, llamadas, respuestas y errores, NO pensamiento interno."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage


def serialize_message(message: BaseMessage) -> dict[str, Any]:
    """Registra el intercambio visible del ciclo ReAct sin cadena de pensamiento."""
    if isinstance(message, HumanMessage):
        return {"tipo": "usuario", "contenido": message.content}
    if isinstance(message, ToolMessage):
        return {"tipo": "herramienta_resultado", "herramienta": message.name,
                "tool_call_id": message.tool_call_id, "contenido": message.content,
                "estado": message.status}
    if isinstance(message, AIMessage):
        calls = [
            {"herramienta": c["name"], "argumentos": c["args"], "id": c["id"]}
            for c in message.tool_calls
        ]
        if calls:
            return {"tipo": "llamada_herramienta", "llamadas": calls}
        return {"tipo": "respuesta_agente", "contenido": message.content}
    return {"tipo": message.type, "contenido": str(message.content)}


def save_trace(thread_id: str, turns: list[dict[str, Any]], path: Path) -> None:
    """Persistencia explícita del log para anexarlo al repositorio."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "tipo": "traza_de_mensajes_y_herramientas",
        "nota": "No registra razonamiento interno del modelo.",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "thread_id": thread_id,
        "turnos": turns,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
