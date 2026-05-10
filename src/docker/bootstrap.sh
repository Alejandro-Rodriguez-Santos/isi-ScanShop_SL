#!/usr/bin/env sh
set -eu

DB_PATH="${DB_PATH:-/data/scanshop.db}"
DB_DIR="$(dirname "$DB_PATH")"

mkdir -p "$DB_DIR"

if [ ! -e "$DB_PATH" ]; then
  touch "$DB_PATH"
  echo "Base de datos creada en: $DB_PATH"
else
  echo "Base de datos encontrada en: $DB_PATH"
fi

if [ ! -w "$DB_DIR" ]; then
  echo "Error: no hay permisos de escritura en el directorio $DB_DIR"
  ls -ld "$DB_DIR" || true
  id || true
  exit 1
fi

if [ ! -w "$DB_PATH" ]; then
  echo "Error: no hay permisos de escritura sobre $DB_PATH"
  ls -l "$DB_PATH" || true
  id || true
  exit 1
fi

exec "$@"
