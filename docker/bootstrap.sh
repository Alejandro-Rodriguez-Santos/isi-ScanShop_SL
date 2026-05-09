#!/usr/bin/env sh
set -eu

RUNTIME_DIR="/app/runtime"
ENV_FILE="${RUNTIME_DIR}/.env"
DB_FILE="${RUNTIME_DIR}/scanshop.db"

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

# Base de datos: crear esquema si no existe (el volumen es persistente)
if [ ! -f "${DB_FILE}" ]; then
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

conn.commit()
conn.close()
os.chmod("/app/runtime/scanshop.db", 0o666)
print("[bootstrap] BD creada correctamente.")
PY
fi