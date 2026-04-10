.PHONY: help setup run clean

VENV = venv
PYTHON = $(VENV)/bin/python3
PIP = $(VENV)/bin/pip

help:
	@echo "Objetivos disponibles:"
	@echo "  setup     - Inicializa el entorno virtual (venv) y descarga las dependencias del bot."
	@echo "  run       - Levanta el bot de Telegram (polling)."
	@echo "  clean     - Borra el entorno virtual y bases de datos locales."

$(VENV)/bin/activate: requirements-bot.txt
	@echo "Creando entorno virtual para el bot..."
	pyenv exec python3.12 -m venv $(VENV) || (pyenv exec python3.12 -m venv --without-pip $(VENV) && curl -sS https://bootstrap.pypa.io/get-pip.py | $(VENV)/bin/python3)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements-bot.txt
	@touch $(VENV)/bin/activate

setup: $(VENV)/bin/activate

run: setup
	@echo "Levantando el Bot de Telegram..."
	$(PYTHON) bot.py

clean:
	@echo "Limpiando archivos del Bot..."
	rm -rf $(VENV)
	rm -rf __pycache__
	rm -f scanshop.db
	@echo "¡Limpieza completada!"
