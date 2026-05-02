"""Validación de entrada y de salida.

Las funciones son puras: reciben datos, devuelven datos (DOP).
"""
from __future__ import annotations

import re
from typing import Any

from models import GenerationRequest, ValidationError


_LENGUAJES_SOPORTADOS = {
    "python", "java", "javascript", "typescript", "c#", "csharp",
    "go", "ruby", "php", "kotlin", "swift", "rust",
}


def validate_request(body: Any) -> tuple[GenerationRequest | None, list[ValidationError]]:
    errores: list[ValidationError] = []

    if not isinstance(body, dict):
        return None, [ValidationError(campo="body", mensaje="El body debe ser un objeto JSON.")]

    lenguaje = body.get("lenguaje")
    codigo = body.get("codigo")

    if not isinstance(lenguaje, str) or not lenguaje.strip():
        errores.append(ValidationError(campo="lenguaje", mensaje="El campo 'lenguaje' es requerido y no puede estar vacío."))

    if not isinstance(codigo, str) or not codigo.strip():
        errores.append(ValidationError(campo="codigo", mensaje="El campo 'codigo' es requerido y no puede estar vacío."))

    if errores:
        return None, errores

    if lenguaje.strip().lower() not in _LENGUAJES_SOPORTADOS:
        errores.append(ValidationError(
            campo="lenguaje",
            mensaje=f"Lenguaje '{lenguaje}' no soportado. Soportados: {sorted(_LENGUAJES_SOPORTADOS)}",
        ))
        return None, errores

    return GenerationRequest(lenguaje=lenguaje.strip(), codigo=codigo.strip()), []


_FENCE_RE = re.compile(r"^```[a-zA-Z0-9_+-]*\n?|\n?```$", re.MULTILINE)

# Heurísticas para detectar que la salida parece código de prueba.
_CODIGO_HINTS = (
    "import ", "from ", "package ", "using ", "func ", "def ",
    "class ", "describe(", "test(", "it(", "@test", "fn ",
    "#[test]", "assert", "expect(", "module ",
)


def sanitize_model_output(raw: str) -> str:
    """Quita fences de markdown si el modelo los incluyó pese al system prompt."""
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = _FENCE_RE.sub("", cleaned).strip()
    return cleaned


def is_coherent_code(text: str) -> bool:
    """Verifica que la salida del modelo parezca código de pruebas y no prosa."""
    if not text or len(text.strip()) < 20:
        return False
    lowered = text.lower()
    if not any(hint in lowered for hint in _CODIGO_HINTS):
        return False
    # Rechaza salidas que comienzan con prosa típica.
    primera = text.lstrip().splitlines()[0].lower()
    if primera.startswith(("aquí", "claro", "por supuesto", "a continuación", "here is", "sure")):
        return False
    return True
