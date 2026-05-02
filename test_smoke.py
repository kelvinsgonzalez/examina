"""Pruebas de humo del proxy. Mockea httpx para no requerir Ollama corriendo.

Cubre: validación 400, éxito 200, salida incoherente 500, modelo caído 500.
"""
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def _ollama_response(text: str):
    request = httpx.Request("POST", "http://localhost:11434/api/generate")
    return httpx.Response(status_code=200, json={"response": text}, request=request)


def test_body_invalido_400():
    r = client.post("/generar-prueba", content="no es json", headers={"content-type": "application/json"})
    assert r.status_code == 400
    assert r.json()["error"] == "body_invalido"


def test_campos_vacios_400():
    r = client.post("/generar-prueba", json={"lenguaje": "", "codigo": ""})
    assert r.status_code == 400
    assert r.json()["error"] == "validacion"


def test_lenguaje_no_soportado_400():
    r = client.post("/generar-prueba", json={"lenguaje": "cobol", "codigo": "x"})
    assert r.status_code == 400


def test_exito_python():
    fake_code = (
        "import unittest\n"
        "class TestSuma(unittest.TestCase):\n"
        "    def test_basico(self):\n"
        "        self.assertEqual(1+1, 2)\n"
    )
    with patch("llm_client.httpx.Client") as MockClient:
        instance = MockClient.return_value.__enter__.return_value
        instance.post.return_value = _ollama_response(fake_code)
        r = client.post("/generar-prueba", json={"lenguaje": "python", "codigo": "def suma(a,b): return a+b"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["lenguaje"] == "python"
    assert "import unittest" in body["codigo_prueba"]
    assert isinstance(body["latencia_ms"], int)


def test_salida_incoherente_500():
    with patch("llm_client.httpx.Client") as MockClient:
        instance = MockClient.return_value.__enter__.return_value
        instance.post.return_value = _ollama_response("Aquí tienes una explicación de cómo probar tu función.")
        r = client.post("/generar-prueba", json={"lenguaje": "python", "codigo": "def f(): pass"})
    assert r.status_code == 500
    assert r.json()["error"] in {"salida_incoherente"}


def test_modelo_no_disponible_500():
    def boom(*a, **kw):
        raise httpx.ConnectError("conexión rechazada")

    with patch("llm_client.httpx.Client") as MockClient:
        instance = MockClient.return_value.__enter__.return_value
        instance.post.side_effect = boom
        r = client.post("/generar-prueba", json={"lenguaje": "python", "codigo": "def f(): pass"})
    assert r.status_code == 500
    body = r.json()
    assert body["error"] == "model_unavailable"
    assert body["codigo_http"] == 500


def test_timeout_500():
    def boom(*a, **kw):
        raise httpx.ReadTimeout("timeout")

    with patch("llm_client.httpx.Client") as MockClient:
        instance = MockClient.return_value.__enter__.return_value
        instance.post.side_effect = boom
        r = client.post("/generar-prueba", json={"lenguaje": "python", "codigo": "def f(): pass"})
    assert r.status_code == 500
    assert r.json()["error"] == "model_timeout"
