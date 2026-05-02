"""Cliente del motor de inferencia (Ollama).

Compatible con la API REST de Ollama: POST /api/generate.
Para LM Studio basta con cambiar OLLAMA_URL al endpoint OpenAI-compatible
y adaptar el payload (no incluido aquí para mantener el alcance acotado).
"""
import os
import time
from typing import Union

import httpx

from models import InferenceFailure, InferenceResult
from prompts import SYSTEM_PROMPT, build_user_prompt
from validators import sanitize_model_output


LLM_URL = os.getenv("LLM_URL", "http://localhost:1234/v1/chat/completions")
LLM_MODEL = os.getenv("LLM_MODEL", "local-model")
LLM_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "60"))

# Temperatura baja => respuestas técnicas, deterministas.
TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.1"))
TOP_P = float(os.getenv("LLM_TOP_P", "0.9"))
NUM_CTX = int(os.getenv("LLM_NUM_CTX", "4096"))


def generate_unit_test(lenguaje: str, codigo: str) -> Union[InferenceResult, InferenceFailure]:
    payload = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(lenguaje, codigo)},
        ],
        "temperature": TEMPERATURE,
        "top_p": TOP_P,
        "max_tokens": NUM_CTX,
        "stream": False,
    }

    started = time.perf_counter()
    try:
        with httpx.Client(timeout=LLM_TIMEOUT_S) as client:
            response = client.post(LLM_URL, json=payload)
        elapsed_ms = int((time.perf_counter() - started) * 1000)

        if response.status_code != 200:
            return InferenceFailure(
                error_type="model_http_error",
                detail=f"LM Studio respondió {response.status_code}: {response.text[:200]}",
                latency_ms=elapsed_ms,
            )

        data = response.json()
        raw = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        if not raw:
            return InferenceFailure(
                error_type="empty_model_response",
                detail="El modelo devolvió una respuesta vacía.",
                latency_ms=elapsed_ms,
            )

        cleaned = sanitize_model_output(raw)
        return InferenceResult(test_code=cleaned, raw_response=raw, latency_ms=elapsed_ms)

    except httpx.ConnectError as e:
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return InferenceFailure(
            error_type="model_unavailable",
            detail=f"No se pudo conectar al motor de inferencia en {LLM_URL}: {e}",
            latency_ms=elapsed_ms,
        )
    except httpx.ReadTimeout:
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return InferenceFailure(
            error_type="model_timeout",
            detail=f"Timeout tras {LLM_TIMEOUT_S}s esperando al modelo.",
            latency_ms=elapsed_ms,
        )
    except httpx.HTTPError as e:
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return InferenceFailure(
            error_type="model_http_error",
            detail=f"Error HTTP: {e}",
            latency_ms=elapsed_ms,
        )
