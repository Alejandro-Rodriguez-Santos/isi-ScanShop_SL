.PHONY: help setup test run-all clean db-backup db-restore

help:
	@echo "Objetivos disponibles:"
	@echo "  setup      - Construye las imágenes Docker"
	@echo "  test       - Ejecuta los tests de la API OCR"
	@echo "  run        - Levanta los servicios sin rebuild"
	@echo "  run-all    - Construye (si hace falta) y levanta todos los servicios"
	@echo "  clean      - Elimina contenedores e imágenes Docker (runtime/ intacto)"
	@echo "  db-backup  - Crea un backup de la base de datos en runtime/"
	@echo "  db-restore - Restaura un archivo .db a runtime/scanshop.db (FILE=ruta)"

setup:
	docker compose build

test:
	@echo "\n=== Ejecutando tests unitarios en Docker ==="
	docker compose run --rm ocr python -m pytest /app/Backend/test_ocr.py /app/Backend/test_api.py -v -s --tb=long --log-cli-level=INFO

run:
	docker compose up

clean:
	docker compose down --rmi all --remove-orphans
	@echo "=== Docker cleanup completado. El código fuente y runtime/ permanecen intactos. ==="

db-backup:
	@mkdir -p runtime/backups
	cp runtime/scanshop.db runtime/backups/scanshop.backup.$(shell date +%Y%m%d_%H%M%S).db
	@echo "=== Backup creado en runtime/backups/ ==="

db-restore:
	@if [ -z "$(FILE)" ]; then echo "Usa: make db-restore FILE=ruta/a/tu.db"; exit 1; fi
	cp $(FILE) runtime/scanshop.db
	@echo "=== Base de datos restaurada desde $(FILE) ==="
