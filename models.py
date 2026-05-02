"""Estructuras de datos inmutables (Data-Oriented Programming).

Toda la comunicación interna usa dataclasses frozen: una vez construidos
no se pueden mutar. Las transformaciones devuelven instancias nuevas.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class GenerationRequest:
    lenguaje: str
    codigo: str


@dataclass(frozen=True)
class ValidationError:
    campo: str
    mensaje: str


@dataclass(frozen=True)
class InferenceResult:
    test_code: str
    raw_response: str
    latency_ms: int


@dataclass(frozen=True)
class InferenceFailure:
    error_type: str
    detail: str
    latency_ms: int


@dataclass(frozen=True)
class LogEntry:
    timestamp: str
    lenguaje: str
    latency_ms: int
    status: str
