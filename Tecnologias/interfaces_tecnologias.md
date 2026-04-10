# 1. TECNOLOGÍAS A USAR

## 1.1. Lenguaje principal
- Python 3.10 o superior.

## 1.2. Tecnologías del estado actual del proyecto
- **python-telegram-bot**: para implementar el bot de Telegram.
- **EasyOCR**: para extraer texto de las imágenes de los tickets.
- **Pillow**: tratamiento básico de imágenes.
- **torch y torchvision**: soporte para EasyOCR.
- **SQLAlchemy**: acceso y mapeo de la base de datos.
- **SQLite**: base de datos local del proyecto.
- **Logging de Python**: registro de eventos y errores.
- **Dataclasses**: definición simple de estructuras temporales del ticket.

## 1.3. Tecnologías previstas en la arquitectura general
- **Flask**: para exponer la API OCR mediante un endpoint REST.
- **Flask (web)**: para la interfaz web en localhost.
- **API de IA (Gemini / OpenAI)**: para traducir consultas en lenguaje natural a SQL.

---

# 2. INTERFACES DEL SISTEMA

## 2.1. Interfaz de usuario por Telegram
Es la interfaz principal actual del sistema.

Permite:
- Enviar una foto del ticket.
- Recibir los datos detectados por OCR.
- Editar comercio, fecha e importe.
- Confirmar el guardado final del ticket.

**Entradas:**
- Imagen del ticket.
- Mensajes de texto.
- Pulsaciones en botones.

**Salidas:**
- Resumen del ticket.
- Solicitudes de corrección.
- Confirmación de guardado.

---

## 2.2. Interfaz OCR
Actualmente integrada en el bot. En el futuro, separada como API.

**Entrada:**
- Imagen del ticket.

**Salida:**
- Texto completo extraído.
- Campos detectados: comercio, fecha, total.

---

## 2.3. Interfaz con la base de datos

Operaciones principales:
- Insertar ticket.
- Leer tickets.
- Consultar tickets.

**Datos almacenados:**
- user_id
- chat_id
- merchant
- date
- total
- currency
- image_path
- raw_text
- created_at

---

## 2.4. Interfaz web futura

Permitirá:
- Ver tickets.
- Ver imágenes.
- Consultar datos.
- Realizar consultas en lenguaje natural.

---

## 2.5. Interfaz IA NL→SQL futura

**Entrada:**
- Pregunta en lenguaje natural.

**Salida:**
- SQL generado.
- Resultados.
- Error (si lo hay).

---

# 3. ESTRUCTURAS DE DATOS

## 3.1. Ticket temporal en memoria

Se utiliza durante la edición antes de guardar.

**Campos:**
- merchant
- date
- total
- raw_text

---

## 3.2. Estados del bot

- `WAITING_PHOTO`
- `WAITING_EDIT_SELECTION`
- `WAITING_NEW_VALUE`

---

## 3.3. Tabla `tickets` (SQLite)

**Campos:**
- id (PK)
- user_id
- chat_id
- merchant
- date
- total
- currency
- image_path
- raw_text
- created_at

---

## 3.4. Intercambio de datos entre componentes

**Usuario ↔ Bot:**
- Imagen
- Mensajes

**Bot ↔ OCR:**
- Imagen
- Texto y campos

**Bot ↔ Base de datos:**
- Ticket validado
- Imagen
- Texto OCR
- Metadatos

**Web ↔ IA (futuro):**
- Pregunta
- SQL
- Resultados