#!/usr/bin/env sh
set -eu

ROOT_DIR="/app"
RUNTIME_DIR="${ROOT_DIR}/runtime"
CONFIG_FILE="${ROOT_DIR}/config.ini"
ENV_FILE="${RUNTIME_DIR}/.env"
DB_FILE="${RUNTIME_DIR}/scanshop.db"
TEST_DB_FILE="${ROOT_DIR}/Bot/test_scanshop.db"

mkdir -p "${RUNTIME_DIR}"

# config.ini
if [ ! -f "${CONFIG_FILE}" ]; then
  cp "${ROOT_DIR}/config.ini.example" "${CONFIG_FILE}"
fi

# .env
if [ ! -f "${ENV_FILE}" ]; then
  cp "${ROOT_DIR}/.env.example" "${ENV_FILE}"
fi

# base de datos
if [ ! -f "${DB_FILE}" ]; then
  if [ -f "${TEST_DB_FILE}" ]; then
    cp "${TEST_DB_FILE}" "${DB_FILE}"
    echo "BD de prueba copiada"
  else
    echo "Creando BD de prueba..."
    python - <<'PY'
import sqlite3

conn = sqlite3.connect("/app/runtime/scanshop.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_user_id TEXT,
    username TEXT,
    first_name TEXT,
    last_name TEXT
)
""")

cur.execute("""
CREATE TABLE tickets (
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
PY
  fi
fi