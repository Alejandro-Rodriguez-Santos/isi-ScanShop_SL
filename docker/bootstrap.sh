#!/usr/bin/env sh
set -eu

APP_DIR=/app
DATA_DIR=/app-data
ENV_FILE="$DATA_DIR/.env"
DB_FILE="$DATA_DIR/scanshop.db"
CONFIG_FILE="$APP_DIR/config.ini"

mkdir -p "$DATA_DIR"

if [ ! -f "$CONFIG_FILE" ]; then
  cat > "$CONFIG_FILE" <<'EOCFG'
[paths]
env_path = /app-data/.env
db_path = /app-data/scanshop.db

[backend]
host = 0.0.0.0
port = 5000

[web]
host = 0.0.0.0
port = 5001
EOCFG
fi

if [ ! -f "$ENV_FILE" ]; then
  cp "$APP_DIR/.env.example" "$ENV_FILE"
  python - <<'PY'
from pathlib import Path
p = Path('/app-data/.env')
text = p.read_text()
text = text.replace('DB_PATH=../Bot/test_scanshop.db', 'DB_PATH=/app-data/scanshop.db')
text = text.replace('OCR_API_URL=http://localhost:5000/ocr', 'OCR_API_URL=http://ocr:5000/ocr')
p.write_text(text)
PY
  echo "[bootstrap] Created $ENV_FILE from .env.example"
  echo "[bootstrap] Edit runtime/.env on the host to set TELEGRAM_TOKEN and any LLM_* values."
fi

if [ ! -f "$DB_FILE" ] && [ -f "$APP_DIR/Bot/test_scanshop.db" ]; then
  cp "$APP_DIR/Bot/test_scanshop.db" "$DB_FILE"
  echo "[bootstrap] Seeded $DB_FILE from Bot/test_scanshop.db"
fi

exec "$@"