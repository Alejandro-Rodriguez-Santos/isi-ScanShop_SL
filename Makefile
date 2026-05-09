.PHONY: help setup test run-all clean

help:
	@echo "Objetivos disponibles:"
	@echo "  setup   - Construye las imágenes Docker"
	@echo "  test    - Ejecuta los tests de la API OCR"
	@echo "  run-all - Construye y levanta todos los servicios con Docker"
	@echo "  clean   - Elimina contenedores, imágenes y volúmenes Docker (deja solo el código fuente)"

setup:
	docker compose build

test:
	@echo "\n=== Ejecutando tests unitarios en Docker ==="
	docker compose run --rm ocr python -m pytest /app/Backend/test_ocr.py /app/Backend/test_api.py -v -s --tb=long --log-cli-level=INFO

run:
	docker compose up

clean:
	docker compose down -v --rmi all --remove-orphans
	@echo "=== Docker cleanup completado. El código fuente permanece intacto. ==="
