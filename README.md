# Proxy Inteligente — Generador de Pruebas Unitarias

Aplicación Python (FastAPI) que actúa como **proxy** entre un cliente y un motor
de inferencia LLM (Ollama). Recibe una función en cualquier lenguaje y devuelve
una **prueba unitaria** lista para ejecutarse.

## Arquitectura

```
cliente ──HTTP──▶ FastAPI (app.py)
                    │
                    ├─ validators.py   (entrada)
                    ├─ models.py       (DOP, dataclasses frozen)
                    ├─ prompts.py      (System Prompt)
                    ├─ llm_client.py ─HTTP─▶ Ollama
                    ├─ validators.py   (salida coherente)
                    └─ logger.py       (Timestamp | Lenguaje | Latencia | Status)
```

Toda la comunicación interna usa `@dataclass(frozen=True, slots=True)` —
estructuras **inmutables**, alineadas con Programación Orientada a Datos (DOP).

## Requisitos

- Python 3.11+
- [Ollama](https://ollama.com/) corriendo localmente con un modelo descargado
  (ej.: `ollama pull llama3.2`)

## Instalación

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Ejecución

```bash
# 1. Asegúrate de que Ollama esté corriendo
ollama serve &
ollama pull llama3.2

# 2. Arranca el proxy
python app.py
# o:  uvicorn app:app --host 0.0.0.0 --port 8000
```

## Variables de entorno (opcionales)

| Variable          | Por defecto                             | Descripción                       |
|-------------------|-----------------------------------------|-----------------------------------|
| `OLLAMA_URL`      | `http://localhost:11434/api/generate`   | Endpoint del motor de inferencia. |
| `OLLAMA_MODEL`    | `llama3.2`                              | Modelo a usar.                    |
| `OLLAMA_TIMEOUT_S`| `60`                                    | Timeout en segundos.              |
| `LLM_TEMPERATURE` | `0.1`                                   | Baja => salidas deterministas.    |
| `LLM_TOP_P`       | `0.9`                                   | Nucleus sampling.                 |
| `LLM_NUM_CTX`     | `4096`                                  | Tamaño de la ventana de contexto. |

## Uso

### Petición exitosa

```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{
        "lenguaje": "Python",
        "codigo": "def suma(a, b):\n    return a + b"
      }'
```

Respuesta:

```json
{
  "lenguaje": "Python",
  "test_code": "import unittest\n\nclass TestSuma(unittest.TestCase):\n    ...",
  "latency_ms": 1843
}
```

### Errores

| HTTP | Caso                                       |
|------|--------------------------------------------|
| 400  | JSON inválido / campo vacío / lenguaje no soportado |
| 422  | El modelo devolvió algo que no parece código |
| 500  | Timeout o motor de inferencia no disponible |

### Log por petición

```
2026-05-02T14:30:21.123+00:00 | Python       |   1843 ms | EXITO
2026-05-02T14:30:35.450+00:00 | Java         |   2210 ms | EXITO
2026-05-02T14:31:02.001+00:00 | -            |      0 ms | FALLO_VALIDACION
2026-05-02T14:31:45.910+00:00 | Python       |    122 ms | FALLO_MODEL_UNAVAILABLE
```

## Lenguajes soportados

Python · Java · JavaScript · TypeScript · C# · Go · Ruby · PHP · Kotlin · Swift · Rust

## Parámetros técnicos

- **Modelo:** `llama3.2` (configurable).
- **Temperatura:** `0.1` — minimiza variabilidad para que la salida sea técnica y reproducible.
- **top_p:** `0.9`.
- **Context window:** `4096` tokens.
- **Timeout:** `60s`.

## Ejemplos

Ver carpeta `examples/`.
