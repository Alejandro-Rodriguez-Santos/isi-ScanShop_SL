.PHONY: help setup test run test-api clean

VENV = venv
PYTHON = $(VENV)/bin/python3
PIP = $(VENV)/bin/pip

help:
	@echo "Uso: make [objetivo]"
	@echo ""
	@echo "Objetivos disponibles:"
	@echo "  setup     - Inicializa el entorno virtual (venv) y descarga las dependencias."
	@echo "  test      - Ejecuta los tests unitarios con pytest (test_ocr.py y test_api.py)."
	@echo "  test-api  - Automatiza el test cURL (crea imagen, levanta servidor Flask, prueba y lo mata)."
	@echo "  run       - Levanta el servidor OCR API en primer plano (foreground)."
	@echo "  clean     - Borra el entorno virtual, cachés, y ficheros residuales."

# Se encarga de sortear el problema de python3-venv si la libreria de OS pip no está instalada.
$(VENV)/bin/activate: requirements-ocr.txt
	@echo "Creando entorno virtual..."
	pyenv exec python3.12 -m venv $(VENV) || (pyenv exec python3.12 -m venv --without-pip $(VENV) && curl -sS https://bootstrap.pypa.io/get-pip.py | $(VENV)/bin/python3)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements-ocr.txt
	@touch $(VENV)/bin/activate

setup: $(VENV)/bin/activate

test: setup
	@echo "Ejecutando tests unitarios..."
	$(PYTHON) -m pytest test_ocr.py test_api.py

test_receipt.jpg: setup create_test_image.py
	@echo "Generando imagen dummy para el test cURL..."
	$(PYTHON) create_test_image.py

test-api: setup test_receipt.jpg
	@echo "Levantando el servidor de la API OCR en background..."
	$(PYTHON) OCR.py & echo $$! > server.pid
	@echo "Esperando 8 segundos a que EasyOCR inicialice en la API..."
	@sleep 8
	@echo "Lanzando el request de prueba con cURL..."
	@curl -s -X POST -F "image=@test_receipt.jpg" http://localhost:5000/ocr > curl_result.json
	@cat curl_result.json
	@echo "\n \nCerrando el servidor local..."
	@kill `cat server.pid` && rm server.pid
	@echo "¡Test cURL completado!"

run: setup
	@echo "Levantando el servidor OCR (Ctrl+C para cerrar)..."
	$(PYTHON) OCR.py

clean:
	@echo "Limpiando archivos..."
	rm -rf $(VENV)
	rm -rf __pycache__
	rm -rf .pytest_cache
	rm -f test_receipt.jpg
	rm -f curl_result.json
	rm -f server.pid
	@echo "¡Limpieza completada!"
