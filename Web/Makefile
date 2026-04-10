.PHONY: help setup run clean

VENV = venv
PYTHON = $(VENV)/bin/python3
PIP = $(VENV)/bin/pip

help:
	@echo "Objetivos disponibles:"
	@echo "  setup     - Inicializa el entorno virtual y descarga las dependencias web."
	@echo "  run       - Levanta el dashboard Web."
	@echo "  clean     - Borra el entorno virtual."

$(VENV)/bin/activate: requirements-web.txt
	@echo "Creando entorno virtual para la Web..."
	pyenv exec python3.12 -m venv $(VENV) || (pyenv exec python3.12 -m venv --without-pip $(VENV) && curl -sS https://bootstrap.pypa.io/get-pip.py | $(VENV)/bin/python3)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements-web.txt
	@touch $(VENV)/bin/activate

setup: $(VENV)/bin/activate

run: setup
	@echo "Levantando el Web Dashboard en http://localhost:5001..."
	$(PYTHON) app.py

clean:
	@echo "Limpiando archivos Web..."
	rm -rf $(VENV)
	rm -rf __pycache__
	@echo "¡Limpieza completada!"
