import json
from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from trace_utils import save_trace, serialize_message


def test_serializa_llamada_tool() -> None:
    msg = AIMessage(content="", tool_calls=[{"name": "buscar_cliente", "args": {"nombre": "Ana"}, "id": "call-1", "type": "tool_call"}])
    result = serialize_message(msg)
    assert result["tipo"] == "llamada_herramienta"
    assert result["llamadas"][0]["herramienta"] == "buscar_cliente"


def test_serializa_resultado() -> None:
    msg = ToolMessage(content='{"ok": true}', tool_call_id="call-1", name="buscar_cliente")
    assert serialize_message(msg)["tipo"] == "herramienta_resultado"


def test_guarda_traza(tmp_path: Path) -> None:
    path = tmp_path / "traza.json"
    save_trace("thread-test", [{"pregunta": "Hola", "eventos": [serialize_message(HumanMessage(content="Hola"))]}], path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["thread_id"] == "thread-test"
    assert data["turnos"][0]["eventos"][0]["tipo"] == "usuario"
