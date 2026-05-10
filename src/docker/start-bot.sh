#!/usr/bin/env sh
set -eu

# Las env vars ya están inyectadas por Docker — no hay que parsear ningún archivo
case "${TELEGRAM_TOKEN:-}" in
  ''|your_telegram_token_here|tu_token_de_telegram)
    echo "[bot] TELEGRAM_TOKEN no configurado. Servicio de bot desactivado."
    tail -f /dev/null
    ;;
  *)
    exec python bot.py
    ;;
esac