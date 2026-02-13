
# GEMINI.md

## Contexto del proyecto

- Este repo contiene un bot de Telegram escrito en Python.
- El bot recibe fotos de tickets y usa EasyOCR para leer el texto del ticket.
- El objetivo principal es extraer el texto completo del ticket y, más adelante, datos clave (total, fecha, etc.).

## Entorno y dependencias

- Versión recomendada de Python: 3.10 o superior.
- Usar SIEMPRE un entorno virtual (venv) dentro del proyecto.
- Dependencias principales:
  - easyocr (mirar https://github.com/JaidedAI/EasyOCR)
  - python-telegram-bot
  - pillow

### Cómo preparar el entorno
1. Crear venv (ejemplo Linux/macOS):
   - `python -m venv venv`
   - `source venv/bin/activate`

2. Crear/actualizar `requirements.txt` con las dependencias necesarias.

3. Instalar dependencias:
   - `pip install -r requirements.txt`

Si no existe `requirements.txt`, generar uno adecuado antes de instalar cosas nuevas.

## Cómo se ejecuta el bot

- Archivo principal del bot: `src/bot.py`.
- Para arrancar el bot:
  1. Activar el venv (ej. `source venv/bin/activate`).
  2. Asegurarse de que las dependencias estén instaladas: `pip install -r requirements.txt`.
  3. Configurar la variable de entorno: `export TELEGRAM_TOKEN='tu_token_aqui'`.
  4. Ejecutar el bot desde la raíz: `python -m src.bot`.

El bot debe:
- Leer el token de Telegram desde una variable de entorno o archivo de configuración (no hardcodear el token en el código).
- Escuchar mensajes y fotos.
- Cuando recibe una foto, descargarla, pasarla por EasyOCR y devolver el texto al usuario.

## Uso de EasyOCR

- Crear un único `Reader` global al inicio, por ejemplo:
  - `reader = easyocr.Reader(['es', 'en'], gpu=False)`
- Para leer un ticket:
  - Guardar la imagen en un archivo temporal.
  - Llamar a `reader.readtext(ruta_imagen, detail=0)` para obtener una lista de líneas de texto.
- Unir las líneas en un string y enviarlo al usuario.

## Estilo de código y convenciones

- Usar Python limpio y legible (PEP8).
- Nombrar funciones y variables de forma descriptiva.
- Añadir comentarios solo donde ayuden a entender la lógica del bot.
- Mantener la lógica de OCR separada en una función o módulo propio cuando sea posible.

## Qué NO hacer

- No instalar dependencias globalmente: usar siempre el venv del proyecto.
- No subir la carpeta `venv/` al repositorio (debe estar en `.gitignore`).
- No hardcodear el token del bot de Telegram en el código; usar config o variables de entorno.
- No cambiar de librería de Telegram (usar `python-telegram-bot` salvo que se indique lo contrario).
- No añadir dependencias nuevas pesadas sin justificar su uso.

## Prioridades para el agente

1. Ayudar a configurar y mantener el entorno (venv, requirements, scripts básicos).
2. Mejorar la robustez del bot (manejo de errores, mensajes claros al usuario).
3. Facilitar la extracción de texto de tickets con EasyOCR.
4. Más adelante, ayudar a extraer campos específicos del ticket (total, fecha, etc.) de forma simple.