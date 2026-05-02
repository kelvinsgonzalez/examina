"""Proxy Inteligente: cliente <-> LLM para generar pruebas unitarias.

Endpoint principal: POST /generate
    Body: {"lenguaje": "<str>", "codigo": "<str>"}
    Respuesta 200: {"lenguaje": ..., "test_code": ..., "latency_ms": ...}
    Respuesta 400: errores de validación de entrada.
    Respuesta 422: salida del modelo no coherente.
    Respuesta 500: timeout / modelo no disponible / error de inferencia.
"""
from dataclasses import asdict

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from llm_client import generate_unit_test
from logger import log_request
from models import InferenceFailure
from validators import is_coherent_code, validate_request


app = FastAPI(
    title="Proxy Inteligente - Generador de Pruebas Unitarias",
    version="1.0.0",
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/generate")
async def generate(request: Request) -> JSONResponse:
    try:
        body = await request.json()
    except Exception:
        log_request(lenguaje="-", latency_ms=0, status="FALLO_BODY_INVALIDO")
        return JSONResponse(
            status_code=400,
            content={"error": "invalid_json", "detail": "El body no es un JSON válido."},
        )

    parsed, errores = validate_request(body)
    if errores:
        lenguaje = body.get("lenguaje", "-") if isinstance(body, dict) else "-"
        log_request(lenguaje=str(lenguaje), latency_ms=0, status="FALLO_VALIDACION")
        return JSONResponse(
            status_code=400,
            content={
                "error": "validation_error",
                "detalles": [asdict(e) for e in errores],
            },
        )

    result = generate_unit_test(parsed.lenguaje, parsed.codigo)

    if isinstance(result, InferenceFailure):
        log_request(lenguaje=parsed.lenguaje, latency_ms=result.latency_ms, status=f"FALLO_{result.error_type.upper()}")
        return JSONResponse(
            status_code=500,
            content={
                "error": result.error_type,
                "detail": result.detail,
                "latency_ms": result.latency_ms,
            },
        )

    if not is_coherent_code(result.test_code):
        log_request(lenguaje=parsed.lenguaje, latency_ms=result.latency_ms, status="FALLO_SALIDA_INCOHERENTE")
        return JSONResponse(
            status_code=422,
            content={
                "error": "incoherent_output",
                "detail": "La respuesta del modelo no parece código de prueba válido.",
                "latency_ms": result.latency_ms,
                "raw_excerpt": result.raw_response[:300],
            },
        )

    log_request(lenguaje=parsed.lenguaje, latency_ms=result.latency_ms, status="EXITO")
    return JSONResponse(
        status_code=200,
        content={
            "lenguaje": parsed.lenguaje,
            "test_code": result.test_code,
            "latency_ms": result.latency_ms,
        },
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=False)
