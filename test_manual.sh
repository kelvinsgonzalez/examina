#!/usr/bin/env bash
# test_manual.sh — Pruebas manuales del proxy contra el servidor en ejecución.

BASE="http://localhost:8002"
PASS=0
FAIL=0

# ── Helpers ──────────────────────────────────────────────────────────────────

bold()  { printf "\033[1m%s\033[0m" "$*"; }
green() { printf "\033[32m%s\033[0m" "$*"; }
red()   { printf "\033[31m%s\033[0m" "$*"; }
cyan()  { printf "\033[36m%s\033[0m" "$*"; }
dim()   { printf "\033[2m%s\033[0m" "$*"; }

separator() { printf "\n%s\n" "────────────────────────────────────────────────────────"; }

check() {
  local name="$1" expected_status="$2" expected_key="$3" body="$4" endpoint="$5"

  separator
  bold "  TEST: $name"
  printf "\n"
  dim "  Esperado HTTP: $expected_status"
  printf "\n"

  response=$(curl -s -o /tmp/proxy_body.json -w "%{http_code}" \
    -X POST "$BASE/$endpoint" \
    -H "Content-Type: application/json" \
    --max-time 120 \
    --data "$body")

  actual_status="$response"
  response_body=$(cat /tmp/proxy_body.json)
  pretty=$(echo "$response_body" | python3 -m json.tool 2>/dev/null || echo "$response_body")

  if [ "$actual_status" = "$expected_status" ]; then
    green "  ✔ HTTP $actual_status — OK"
  else
    red "  ✘ HTTP $actual_status — Se esperaba $expected_status"
    FAIL=$((FAIL + 1))
    printf "\n  Respuesta:\n"
    dim "  $pretty"
    printf "\n"
    return
  fi

  if [ -n "$expected_key" ]; then
    if echo "$response_body" | grep -q "\"$expected_key\""; then
      green "  ✔ Campo '$expected_key' presente en la respuesta"
    else
      red "  ✘ Campo '$expected_key' NO encontrado en la respuesta"
      FAIL=$((FAIL + 1))
      printf "\n  Respuesta:\n"
      dim "  $pretty"
      printf "\n"
      return
    fi
  fi

  PASS=$((PASS + 1))
  printf "\n  Respuesta:\n"
  cyan "$(echo "$pretty" | sed 's/^/  /')"
  printf "\n"
}

check_get() {
  local name="$1" expected_status="$2" path="$3"

  separator
  bold "  TEST: $name"
  printf "\n"

  response=$(curl -s -o /tmp/proxy_body.json -w "%{http_code}" \
    -X GET "$BASE/$path" --max-time 10)

  actual_status="$response"
  response_body=$(cat /tmp/proxy_body.json)
  pretty=$(echo "$response_body" | python3 -m json.tool 2>/dev/null || echo "$response_body")

  if [ "$actual_status" = "$expected_status" ]; then
    green "  ✔ HTTP $actual_status — OK"
    PASS=$((PASS + 1))
  else
    red "  ✘ HTTP $actual_status — Se esperaba $expected_status"
    FAIL=$((FAIL + 1))
  fi

  printf "\n  Respuesta:\n"
  cyan "$(echo "$pretty" | sed 's/^/  /')"
  printf "\n"
}

# ── Header ────────────────────────────────────────────────────────────────────

printf "\n"
bold "  PROXY INTELIGENTE — SUITE DE PRUEBAS MANUALES"
printf "\n"
dim "  Servidor: $BASE"
printf "\n"

# ── Tests ─────────────────────────────────────────────────────────────────────

check_get \
  "Health check" \
  "200" \
  "health"

check \
  "Body inválido (no JSON) → 400" \
  "400" "body_invalido" \
  "esto no es json" \
  "generar-prueba"

check \
  "Campos vacíos → 400" \
  "400" "error" \
  '{"lenguaje": "", "codigo": ""}' \
  "generar-prueba"

check \
  "Lenguaje no soportado (cobol) → 400" \
  "400" "error" \
  '{"lenguaje": "cobol", "codigo": "DISPLAY HELLO"}' \
  "generar-prueba"

check \
  "Petición válida — Python (llama al modelo)" \
  "200" "codigo_prueba" \
  '{"lenguaje": "python", "codigo": "def suma(a, b):\n    return a + b"}' \
  "generar-prueba"

check \
  "Petición válida — JavaScript" \
  "200" "codigo_prueba" \
  '{"lenguaje": "javascript", "codigo": "function multiplica(a, b) { return a * b; }"}' \
  "generar-prueba"

# ── Resumen ───────────────────────────────────────────────────────────────────

separator
printf "\n"
bold "  RESUMEN"
printf "\n"
green "  ✔ Pasaron: $PASS"
printf "\n"
if [ "$FAIL" -gt 0 ]; then
  red "  ✘ Fallaron: $FAIL"
else
  green "  ✘ Fallaron: $FAIL"
fi
printf "\n"
separator
printf "\n"
