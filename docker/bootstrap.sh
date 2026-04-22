#!/usr/bin/env sh
set -eu

RUNTIME_DIR="/app/runtime"
ENV_FILE="${RUNTIME_DIR}/.env"
DB_FILE="${RUNTIME_DIR}/scanshop.db"
TEST_DB_FILE="/app/Bot/test_scanshop.db"

mkdir -p "${RUNTIME_DIR}"

# Generar runtime/.env siempre desde las variables de entorno de Docker
# (las recibe de docker-compose, que las lee del .env raíz del proyecto)
cat > "${ENV_FILE}" <<EOF
DB_PATH=${DB_PATH:-/app/runtime/scanshop.db}
TELEGRAM_TOKEN=${TELEGRAM_TOKEN:-}
OCR_API_URL=${OCR_API_URL:-http://ocr:5000/ocr}
LLM_PROVIDER=${LLM_PROVIDER:-}
LLM_API_KEY=${LLM_API_KEY:-}
LLM_BASE_URL=${LLM_BASE_URL:-}
LLM_MODEL=${LLM_MODEL:-}
EOF

# Base de datos: solo crear si no existe (el volumen es persistente)
if [ ! -f "${DB_FILE}" ]; then
  if [ -f "${TEST_DB_FILE}" ]; then
    cp "${TEST_DB_FILE}" "${DB_FILE}"
    echo "[bootstrap] BD de prueba copiada desde test_scanshop.db"
  else
    echo "[bootstrap] Creando BD vacía con esquema base..."
    python - <<'PY'
import sqlite3

conn = sqlite3.connect("/app/runtime/scanshop.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_user_id TEXT,
    username TEXT,
    first_name TEXT,
    last_name TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    ocr_text TEXT,
    total_amount REAL,
    currency TEXT,
    ticket_date TEXT,
    vendor TEXT,
    image BLOB,
    created_at TEXT,
    updated_at TEXT,
    city TEXT,
    country TEXT
)
""")

cur.execute("INSERT INTO users (telegram_user_id, username, first_name) VALUES ('1','juan','Juan')")
cur.execute("""
INSERT INTO tickets (user_id, total_amount, currency, ticket_date, vendor, city, country)
VALUES (1, 79.0, 'EUR', '2024-01-25', 'Repsol', 'Madrid', 'España')
""")

conn.commit()
conn.close()
print("[bootstrap] BD creada correctamente.")
PY
  fi
fi