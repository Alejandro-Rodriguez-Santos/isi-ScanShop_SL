.PHONY: help setup test run-api run-bot run-all clean

help:
	@echo "Objetivos globales disponibles:"
	@echo "  setup     - Inicializa los entornos virtuales para la API y el Bot."
	@echo "  test      - Ejecuta los tests de la API OCR."
	@echo "  run-api   - Levanta solo la API OCR."
	@echo "  run-bot   - Levanta solo el Bot de Telegram."
	@echo "  run-all   - Levanta tanto la API OCR como el Bot simultáneamente."
	@echo "  clean     - Borra los entornos y cachés de todo el proyecto."

setup:
	@echo "\n=== Configurando Backend (API OCR) ==="
	$(MAKE) -C Backend setup
	@echo "\n=== Configurando Bot de Telegram ==="
	$(MAKE) -C Bot setup

test:
	@echo "\n=== Ejecutando tests de integración ==="
	$(MAKE) -C Backend test
	$(MAKE) -C Backend test-api

run-api:
	@echo "\n=== Levantando API OCR ==="
	$(MAKE) -C Backend run

run-bot:
	@echo "\n=== Levantando Bot de Telegram ==="
	$(MAKE) -C Bot run

# Usa -j 2 para ejecutar dos comandos en paralelo en la misma terminal
run-all:
	@echo "\n=== Levantando todo (OCR + Bot) ==="
	@echo "Usa Ctrl+C para apagar ambos servidores."
	$(MAKE) -j 2 run-api run-bot

clean:
	@echo "\n=== Limpiando Backend ==="
	$(MAKE) -C Backend clean
	@echo "\n=== Limpiando Bot ==="
	$(MAKE) -C Bot clean
