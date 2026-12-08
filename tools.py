"""Herramientas propias: simulan consultas de una base de datos de pedidos.

No existen rutas if/else para elegir herramientas a partir del prompt.
Las condiciones aquí solo validan datos y gestionan errores operacionales.
"""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path
from typing import Any

from langchain_core.tools import tool

DATA_DIR = Path(__file__).resolve().parent / "data"


def _read_json(filename: str) -> list[dict[str, Any]]:
    """Carga registros locales; en producción este método usaría una BD real."""
    path = DATA_DIR / filename
    with path.open("r", encoding="utf-8") as stream:
        data = json.load(stream)
    if not isinstance(data, list):
        raise ValueError(f"Formato inválido: {filename}")
    return data


def _normalize(value: str) -> str:
    ascii_value = unicodedata.normalize("NFKD", value)
    return "".join(char for char in ascii_value if not unicodedata.combining(char)).casefold().strip()


def find_clients_by_name(nombre: str) -> dict[str, Any]:
    """Lógica pura para buscar nombres completos o parciales."""
    term = _normalize(nombre)
    if len(term) < 2:
        return {"ok": False, "error": "Nombre demasiado corto; pedí un nombre más específico."}
    clients = [c for c in _read_json("clientes.json") if term in _normalize(str(c["nombre"]))]
    if not clients:
        return {"ok": False, "error": "No se encontró el cliente. Pedí verificar el nombre o el ID."}
    return {"ok": True, "clientes": [{"cliente_id": c["cliente_id"], "nombre": c["nombre"]} for c in clients]}


def find_orders_by_client(cliente_id: int) -> dict[str, Any]:
    """Consulta de pedidos que devuelve total, cantidad y el último pedido."""
    clients = _read_json("clientes.json")
    if not any(c["cliente_id"] == cliente_id for c in clients):
        return {"ok": False, "error": f"No existe cliente_id={cliente_id}. Consultá buscar_cliente."}
    orders = [o for o in _read_json("pedidos.json") if o["cliente_id"] == cliente_id]
    orders.sort(key=lambda o: (o["fecha"], o["pedido_id"]))
    return {
        "ok": True,
        "cliente_id": cliente_id,
        "cantidad": len(orders),
        "total": sum(o["total"] for o in orders),
        "moneda": "ARS",
        "pedidos": orders,
        "ultimo_pedido": orders[-1] if orders else None,
    }


def find_order_by_id(pedido_id: str) -> dict[str, Any]:
    """Consulta directa de un pedido específico por su código."""
    code = pedido_id.strip().upper()
    order = next((o for o in _read_json("pedidos.json") if o["pedido_id"] == code), None)
    if order is None:
        return {"ok": False, "error": f"No existe el pedido {code}. Verificá el código o consultá los pedidos del cliente."}
    return {"ok": True, "pedido": order, "moneda": "ARS"}


@tool
def buscar_cliente(nombre: str) -> dict[str, Any]:
    """Busca un cliente en el catálogo local a partir de su nombre o apellido.

    Usala cuando la pregunta mencione una persona y necesites conocer su
    cliente_id para consultar sus pedidos. Acepta nombres parciales, devuelve
    uno o varios clientes con ID, o un error recuperable si falta precisión.
    No adivines el ID de una persona: primero consultá esta herramienta.
    """
    return find_clients_by_name(nombre)


@tool
def buscar_pedidos(cliente_id: int) -> dict[str, Any]:
    """Consulta todos los pedidos de un cliente conocido por su cliente_id.

    Usala para responder cantidad de pedidos, importe total, fechas, estados
    y cuál fue el último pedido. Si solo tenés el nombre del cliente, usá
    primero buscar_cliente para obtener su ID. Devuelve pedidos ordenados
    cronológicamente, último pedido, cantidad y total en pesos argentinos.
    Si el ID no existe, devuelve un error recuperable: consultá el cliente
    correcto o pedí una aclaración, sin inventar datos.
    """
    return find_orders_by_client(cliente_id)


@tool
def buscar_pedido_por_id(pedido_id: str) -> dict[str, Any]:
    """Consulta el estado, fecha, importe y cliente de un pedido puntual.

    Usala cuando la persona dé un código PED-... o cuando quieras ampliar
    la información de un pedido identificado previamente. Si el código no
    existe, intentá recuperar el código correcto desde buscar_pedidos, si
    tenés el cliente_id, o pedí aclaración en lugar de inventar resultados.
    """
    return find_order_by_id(pedido_id)


TOOLS = [buscar_cliente, buscar_pedidos, buscar_pedido_por_id]
