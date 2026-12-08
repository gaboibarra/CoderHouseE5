"""Pruebas locales de las herramientas sin gastar tokens de API."""
from tools import find_clients_by_name, find_order_by_id, find_orders_by_client


def test_nombre_con_acento() -> None:
    clients = find_clients_by_name("ana garcia")
    assert clients["ok"] is True
    assert clients["clientes"][0]["cliente_id"] == 102


def test_dos_consultas_componen_resultado() -> None:
    client_id = find_clients_by_name("Ana García")["clientes"][0]["cliente_id"]
    result = find_orders_by_client(client_id)
    assert result["cantidad"] == 3
    assert result["total"] == 14500
    assert result["ultimo_pedido"]["pedido_id"] == "PED-102-003"


def test_estado_pedido() -> None:
    result = find_order_by_id("ped-102-003")
    assert result["ok"] is True
    assert result["pedido"]["estado"] == "en preparación"


def test_error_id_inexistente() -> None:
    result = find_orders_by_client(999)
    assert result["ok"] is False
    assert "error" in result


def test_error_nombre_ambiguo_o_inexistente() -> None:
    assert find_clients_by_name("x")["ok"] is False
    assert find_clients_by_name("Inexistente")["ok"] is False


def test_error_pedido_inexistente() -> None:
    assert find_order_by_id("PED-999")["ok"] is False
