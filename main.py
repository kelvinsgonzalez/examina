"""Proxy Inteligente: cliente HTTP <-> LLM (Ollama).

FastAPI orquesta:
  1. Validación del body JSON.
  2. Llamada al motor de inferencia (DOP: datos -> datos).
  3. Validación de coherencia de salida.
  4. Logging por petición: Timestamp | Lenguaje | Latencia | Status.
  5. Manejo de errores con HTTP 500 estructurado.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from llm_client import generate_unit_test
from models import InferenceFailure, InferenceResult, LogEntry
from validators import is_coherent_code, validate_request


app = FastAPI(title="Proxy Inteligente de Pruebas Unitarias", version="1.0.0")


def _log(entry: LogEntry) -> None:
    print(
        f"{entry.timestamp} | {entry.lenguaje:<12} | {entry.latency_ms:>6} ms | {entry.status}",
        flush=True,
    )


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _error_payload(error: str, detalle: str, codigo_http: int) -> dict[str, Any]:
    return {"error": error, "detalle": detalle, "codigo_http": codigo_http}


@app.post("/generar-prueba")
async def generar_prueba(request: Request) -> JSONResponse:
    timestamp = _now_iso()

    # 1. Parseo defensivo del body.
    try:
        body = await request.json()
    except Exception:
        _log(LogEntry(timestamp=timestamp, lenguaje="-", latency_ms=0, status="FALLO_BODY"))
        return JSONResponse(
            status_code=400,
            content=_error_payload("body_invalido", "El body no es JSON válido.", 400),
        )

    # 2. Validación de campos.
    req, errores = validate_request(body)
    if errores or req is None:
        _log(LogEntry(timestamp=timestamp, lenguaje="-", latency_ms=0, status="FALLO_VALIDACION"))
        return JSONResponse(
            status_code=400,
            content={
                "error": "validacion",
                "detalle": "Campos inválidos o vacíos.",
                "campos": [{"campo": e.campo, "mensaje": e.mensaje} for e in errores],
                "codigo_http": 400,
            },
        )

    # 3. Inferencia.
    resultado = generate_unit_test(req.lenguaje, req.codigo)

    if isinstance(resultado, InferenceFailure):
        _log(LogEntry(
            timestamp=timestamp,
            lenguaje=req.lenguaje,
            latency_ms=resultado.latency_ms,
            status=f"FALLO:{resultado.error_type}",
        ))
        return JSONResponse(
            status_code=500,
            content=_error_payload(resultado.error_type, resultado.detail, 500),
        )

    # 4. Validación de salida (coherencia de código).
    assert isinstance(resultado, InferenceResult)
    if not is_coherent_code(resultado.test_code):
        _log(LogEntry(
            timestamp=timestamp,
            lenguaje=req.lenguaje,
            latency_ms=resultado.latency_ms,
            status="FALLO_SALIDA_INCOHERENTE",
        ))
        return JSONResponse(
            status_code=500,
            content=_error_payload(
                "salida_incoherente",
                "El modelo devolvió texto que no parece código de pruebas.",
                500,
            ),
        )

    # 5. Éxito.
    _log(LogEntry(
        timestamp=timestamp,
        lenguaje=req.lenguaje,
        latency_ms=resultado.latency_ms,
        status="EXITO",
    ))
    return JSONResponse(
        status_code=200,
        content={
            "lenguaje": req.lenguaje,
            "codigo_prueba": resultado.test_code,
            "latencia_ms": resultado.latency_ms,
        },
    )


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
