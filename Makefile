# Makefile for ScanShop Telegram Bot

VENV_DIR = venv
PYTHON = $(VENV_DIR)/bin/python
PIP = $(VENV_DIR)/bin/pip

.PHONY: all setup install run clean help

help:
	@echo "Opciones disponibles:"
	@echo "  make setup   - Crea el entorno virtual y desarrolla las dependencias"
	@echo "  make install - Instala las dependencias de requirements.txt"
	@echo "  make run     - Ejecuta el bot (requiere TELEGRAM_TOKEN)"
	@echo "  make clean   - Elimina el entorno virtual y archivos temporales"

# Crear venv e instalar dependencias
setup:
	@echo "Creando entorno virtual..."
	python3 -m venv $(VENV_DIR)
	@echo "Instalando dependencias..."
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	@echo "Instalación completada."

# Sólo instalar dependencias
install:
	$(PIP) install -r requirements.txt

# Ejecutar el bot
run:
	@if [ -z "$$TELEGRAM_TOKEN" ]; then \
		echo "ERROR: La variable de entorno TELEGRAM_TOKEN no está configurada."; \
		exit 1; \
	fi
	$(PYTHON) -m src.bot

# Limpiar archivos temporales y venv
clean:
	rm -rf $(VENV_DIR)
	rm -rf tmp/*
	find . -type d -name "__pycache__" -exec rm -rf {} +
