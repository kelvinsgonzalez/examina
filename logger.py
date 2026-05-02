"""Logger estructurado.

Imprime una línea por petición:
    Timestamp | Lenguaje | Latencia (ms) | Status
"""
import sys
from datetime import datetime, timezone

from models import LogEntry


def log_request(lenguaje: str, latency_ms: int, status: str) -> LogEntry:
    entry = LogEntry(
        timestamp=datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        lenguaje=lenguaje,
        latency_ms=latency_ms,
        status=status,
    )
    line = f"{entry.timestamp} | {entry.lenguaje:<12} | {entry.latency_ms:>6} ms | {entry.status}"
    print(line, file=sys.stdout, flush=True)
    return entry
