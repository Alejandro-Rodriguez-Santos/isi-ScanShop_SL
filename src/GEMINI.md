# GEMINI.md

## Contexto del proyecto

- Este repo contiene un sistema de **gestión de tickets** centrado en un bot de Telegram.
- Flujo general:
  1. El usuario envía una **foto de un ticket** al bot de Telegram.
  2. El bot envía esa imagen a una **API OCR** (Flask + EasyOCR).
  3. La API OCR hace:
     - OCR del ticket.
     - Limpieza y extracción de campos clave (importe, fecha, comercio, etc.).
     - Devuelve un JSON estructurado con texto completo y campos ya detectados.
  4. El bot muestra esos campos al usuario en Telegram, permitiendo **editar/corregir y añadir campos** desde el propio chat.
  5. Tras la **confirmación** del usuario, el bot guarda en la **BBDD**:
     - Texto OCR.
     - Campos estructurados corregidos.
     - **La imagen original del ticket**.
  6. Una **interfaz web en localhost** permite:
     - Ver los tickets guardados (incluyendo la imagen).
     - Hacer consultas en lenguaje natural que una IA traduce a SQL y ejecuta sobre la BBDD.

- Idioma inicial de los tickets: **español**.
- El bot funciona en modo **polling**.

***

## Arquitectura general

Componentes principales:

1. **Bot de Telegram**
   - Recibe fotos y mensajes de texto.
   - Envía la imagen a la API OCR y recibe un JSON con:
     - Texto completo del ticket.
     - Campos detectados (importe, fecha, comercio, etc.).
   - Presenta esos campos en el chat y ofrece edición/corrección.
   - Tras confirmación, guarda en la BBDD:
     - Datos finales (campos corregidos).
     - Texto OCR original.
     - Imagen original del ticket (como BLOB).

2. **API OCR (Flask + EasyOCR + parsing de tickets)**
   - Endpoint REST (p. ej. `POST /ocr`).
   - Recibe la imagen del ticket.
   - Realiza:
     - OCR con EasyOCR.
     - Normalización del texto.
     - Extracción de campos típicos de tickets (importe, fecha, comercio, etc.) usando reglas/heurísticas.
   - Devuelve un JSON con:
     - Texto completo.
     - Lista de líneas.
     - Campos estructurados (`fields`).
     - Confianza opcional.
     - Información de error (si procede).

3. **Base de datos (SQLite inicialmente)**
   - Guarda usuarios y tickets.
   - En cada ticket se almacena:
     - Texto OCR.
     - Campos estructurados confirmados.
     - Imagen del ticket (BLOB).
     - Metadatos de usuario y tiempos.

4. **Interfaz web localhost + IA NL→SQL**
   - Interfaz para:
     - Listar y visualizar tickets (incluida la imagen).
     - Filtrar/buscar tickets.
   - Formulario de consulta en lenguaje natural:
     - Envía la pregunta a una API de IA NL→SQL.
     - La IA genera SQL, se ejecuta contra la BBDD y se muestran los resultados.

***

## Entorno y dependencias

- Versión recomendada de Python: **3.10 o superior**.
- Usar SIEMPRE un entorno virtual (venv) dentro del proyecto.

Dependencias principales (por componente):

- **Bot de Telegram**
  - `python-telegram-bot`
  - `requests` (u otra librería HTTP)
  - Cliente de BBDD (`sqlite3` estándar o `sqlalchemy`)

- **API OCR**
  - `flask`
  - `easyocr`
  - `pillow` (si hace falta para tratar imágenes)

- **Interfaz localhost / IA NL→SQL**
  - Framework web (`flask` o `fastapi`)
  - Cliente de BBDD
  - Cliente de la API de IA (Gemini, OpenAI, etc.)

### Preparación del entorno

1. Crear venv (ejemplo Linux/macOS):
   - `python -m venv venv`
   - `source venv/bin/activate`

2. Crear/actualizar `requirements.txt` o varios (`requirements-bot.txt`, `requirements-ocr.txt`, `requirements-web.txt`).

3. Instalar dependencias:
   - `pip install -r requirements.txt`

No subir `venv/` al repositorio (añadir a `.gitignore`).

***

## Identidad de usuario

- Identificador principal: **`telegram_user_id` = `user.id` numérico de Telegram**.
- Además se pueden guardar:
  - `username` (puede cambiar o no existir)
  - `first_name`
  - `last_name`

Este `telegram_user_id` se usa para asociar tickets a cada usuario y filtrar por persona.

***

## Diseño de la BBDD (esquema inicial, SQLite)

### Tabla `users`

- `id` INTEGER PRIMARY KEY AUTOINCREMENT  
- `telegram_user_id` INTEGER UNIQUE NOT NULL  
- `username` TEXT NULL  
- `first_name` TEXT NULL  
- `last_name` TEXT NULL  

### Tabla `tickets`

- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `user_id` INTEGER NOT NULL          — FK a `users.id`
- `ocr_text` TEXT NOT NULL            — texto completo del ticket
- `total_amount` REAL NULL            — importe total
- `currency` TEXT NULL                — p. ej. `"EUR"`
- `ticket_date` TEXT NULL             — fecha en formato ISO `YYYY-MM-DD`
- `vendor` TEXT NULL                  — nombre del comercio
- `image` BLOB NOT NULL               — imagen original del ticket (bytes)
- `created_at` TEXT NOT NULL          — fecha/hora de inserción
- `updated_at` TEXT NOT NULL          — fecha/hora de última modificación

En el futuro se pueden añadir campos extra (IVA, categoría, tags, etc.).

***

## API OCR (Flask + EasyOCR + extracción de campos)

### Objetivo

- API REST que reciba una imagen y devuelva:
  - Texto OCR.
  - Campos de ticket ya extraídos y normalizados.
  - Metadatos opcionales y errores.

### Flujo interno

1. Al arrancar:
   - Crear un `Reader` global:
     - `reader = easyocr.Reader(['es'], gpu=False)`.

2. Endpoint principal (`POST /ocr`):
   - Entrada:
     - Imagen como archivo (`multipart/form-data`).
   - Proceso:
     - Leer/guardar la imagen.
     - Hacer OCR (`reader.readtext(..., detail=0)`).
     - Unir las líneas en un único string.
     - Pasar el texto por la lógica de extracción de tickets (regex/heurísticas).
   - Salida:
     - JSON con texto, líneas y campos.

### Formato de respuesta (propuesto)

Éxito:

```json
{
  "text": "Texto completo del ticket...",
  "lines": ["Línea 1", "Línea 2"],
  "language": "es",
  "fields": {
    "total_amount": 23.45,
    "ticket_date": "2024-03-10",
    "vendor": "MERCADONA",
    "currency": "EUR"
  },
  "confidence": {
    "total_amount": 0.9,
    "ticket_date": 0.8,
    "vendor": 0.6
  },
  "error": null
}
```

Error:

```json
{
  "text": null,
  "lines": [],
  "language": null,
  "fields": null,
  "confidence": null,
  "error": "Descripción del error"
}
```

***

## Flujo de interacción en Telegram

### 1. Recepción de imagen

- El bot:
  - Detecta una foto de ticket.
  - Descarga la imagen (bytes).
  - Llama a la API OCR (`POST /ocr`) enviando la imagen.
  - Recibe el JSON estructurado con texto + `fields`.

### 2. Presentación de campos y edición

- El bot muestra al usuario algo como:

  > He detectado:  
  > Fecha: 2024-03-10  
  > Importe: 23.45 €  
  > Comercio: MERCADONA  
  >
  > ¿Quieres editar algún campo?

- Ofrece botones/comandos:
  - `[Editar fecha]`
  - `[Editar importe]`
  - `[Editar comercio]`
  - `[Guardar]`
  - `[Cancelar]`

- Si el usuario elige editar un campo:
  - El bot pide el nuevo valor ("Escribe el nuevo importe", etc.).
  - Actualiza el valor en memoria.
  - Muestra de nuevo el resumen actualizado.

- Manejo de estados:
  - Usar `ConversationHandler` o una máquina de estados simple:
    - Esperando foto.
    - Mostrando campos.
    - Esperando nuevo valor de `campo_x`.
    - Esperando confirmación.

### 3. Confirmación y guardado

- Al pulsar **Guardar** (o comando de confirmación):
  - El bot:
    - Asegura que el usuario existe en `users` (insert/update).
    - Inserta un registro en `tickets` con:
      - `user_id` correspondiente.
      - `ocr_text` (texto completo del JSON de la API OCR).
      - Campos `total_amount`, `ticket_date`, `vendor`, `currency`, etc. con los valores corregidos.
      - `image` con los bytes de la foto original.
      - `created_at`, `updated_at`.

- Respuesta al usuario:
  - Mensaje tipo: “Ticket guardado correctamente ✅”.

***

## Interfaz localhost y consultas NL→SQL

### Funcionalidad

- Interfaz web local que permite:
  - Ver una lista de tickets.
  - Ver detalle de un ticket:
    - Texto OCR.
    - Campos estructurados.
    - Imagen (renderizada a partir del BLOB).
  - Filtrar por usuario, fecha, importe, comercio, etc.
  - Hacer consultas en lenguaje natural sobre la BBDD.

### Consultas en lenguaje natural

- La interfaz tendrá un campo de texto para preguntas tipo:
  - “¿Cuánto he gastado en total este mes?”
  - “Tickets del último mes en MERCADONA.”
- Al enviar, se llama a una API de IA NL→SQL:

  - Entrada (ejemplo JSON):
    ```json
    {
      "question": "¿Cuánto he gastado este mes?"
    }
    ```
  - La API:
    - Usa un modelo de IA.
    - Genera una sentencia SQL segura sobre el esquema (`tickets`, `users`).
    - Ejecuta la consulta.
  - Salida:
    ```json
    {
      "sql": "SELECT SUM(total_amount) AS total FROM tickets WHERE ...",
      "rows": [
        { "total": 123.45 }
      ],
      "error": null
    }
    ```

- La interfaz muestra al usuario los resultados y, opcionalmente, el SQL generado.

***

## Estilo de código y convenciones

- Python legible, cumpliendo **PEP8**.
- Separación clara de responsabilidades:
  - Bot de Telegram.
  - API OCR.
  - Lógica de acceso a BBDD.
  - Interfaz web / NL→SQL.
- Configuración mediante variables de entorno:
  - `TELEGRAM_TOKEN`
  - `OCR_API_URL`
  - `NL2SQL_API_URL`
  - Claves de la API de IA (si aplica).
- Comentarios solo donde añadan claridad real.

***

## Qué NO hacer

- No instalar dependencias globalmente (usar siempre el venv del proyecto).
- No subir la carpeta `venv/` al repositorio.
- No hardcodear:
  - Token de Telegram.
  - Claves de IA.
  - Rutas sensibles.
- No mezclar toda la lógica en un solo archivo monolítico.
- No permitir que la IA genere SQL peligrosos:
  - Limitar a `SELECT`.
  - Tablas en lista blanca.
  - Validar sintaxis antes de ejecutar.
- No cambiar de librería de Telegram sin motivo (usar `python-telegram-bot` salvo decisión explícita).

***

## Prioridades para el agente

1. Ayudar a mantener la estructura del repo (carpetas para bot, API OCR, interfaz) y el entorno (venv, requirements).
2. Definir y documentar el contrato JSON de la API OCR (incluyendo `fields` y manejo de errores).
3. Guiar en la implementación del flujo de edición y confirmación de campos en Telegram.
4. Ayudar a diseñar el esquema SQLite y el acceso a la BBDD (incluyendo almacenamiento BLOB de la imagen).
5. Más adelante, ayudar a implementar la interfaz localhost y la API NL→SQL de forma segura y extensible.
