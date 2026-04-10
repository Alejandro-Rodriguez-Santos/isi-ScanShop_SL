.PHONY: help setup test run-api run-bot run-web run-all clean check-pyenv

PYTHON_VERSION = 3.12

help:
	@echo "Objetivos globales disponibles:"
	@echo "  setup     - Inicializa los entornos virtuales (API, Bot, Web)."
	@echo "  test      - Ejecuta los tests de la API OCR."
	@echo "  run-api   - Levanta solo la API OCR."
	@echo "  run-bot   - Levanta solo el Bot de Telegram."
	@echo "  run-web   - Levanta solo el Dashboard Web Localhost."
	@echo "  run-all   - Levanta TODO simultáneamente (OCR + Bot + Web)."
	@echo "  clean     - Borra los entornos y cachés de todo el proyecto."

check-pyenv:
	@if ! command -v pyenv &> /dev/null; then \
		echo "Instalando pyenv..."; \
		curl https://pyenv.run | bash; \
	fi
	@if ! pyenv versions | grep -q $(PYTHON_VERSION); then \
		echo "Instalando Python $(PYTHON_VERSION)..."; \
		pyenv install $(PYTHON_VERSION); \
	fi
	@echo "3.12" > .python-version

setup: check-pyenv
	@echo "\n=== Configurando Backend (API OCR) ==="
	$(MAKE) -C Backend setup
	@echo "\n=== Configurando Bot de Telegram ==="
	$(MAKE) -C Bot setup
	@echo "\n=== Configurando Web Dashboard ==="
	$(MAKE) -C Web setup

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

run-web:
	@echo "\n=== Levantando Web Dashboard ==="
	$(MAKE) -C Web run

# Usa -j 3 para ejecutar tres comandos en paralelo en la misma terminal
run-all:
	@echo "\n=== Levantando todo (OCR + Bot + Web) ==="
	@echo "Usa Ctrl+C para apagar los servidores."
	$(MAKE) -j 3 run-api run-bot run-web

clean:
	@echo "\n=== Limpiando Backend ==="
	$(MAKE) -C Backend clean
	@echo "\n=== Limpiando Bot ==="
	$(MAKE) -C Bot clean
	@echo "\n=== Limpiando Web ==="
	$(MAKE) -C Web clean
