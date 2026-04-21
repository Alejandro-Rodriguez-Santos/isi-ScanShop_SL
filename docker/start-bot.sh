#!/usr/bin/env sh
set -eu
ENV_FILE=/app-data/.env
TOKEN=$(awk -F= '/^TELEGRAM_TOKEN=/{print substr($0,index($0,$2))}' "$ENV_FILE" 2>/dev/null || true)
case "$TOKEN" in
  ''|your_telegram_token_here|tu_token_de_telegram)
    echo "[bot] TELEGRAM_TOKEN not configured. Bot service disabled."
    tail -f /dev/null
    ;;
  *)
    exec python Bot/bot.py
    ;;
esac
