# ScanShop — Guía de inicio completa

- Integrantes: DENÍS ALBERCA GARCÍA, ALEJANDRO RODRÍGUEZ SANTOS, RAFAEL GARCÍA SÁNCHEZ

ScanShop es un sistema de gestión de gastos con un **Bot de Telegram** como interfaz principal, un **motor OCR** para extraer datos de tickets fotografiados, y un **Dashboard Web** para visualizar el histórico.

![](media/OCR.png)


![](media/dashboard.png)


---

## Índice

1. [Arquitectura](#1-arquitectura)
2. [Requisitos](#2-requisitos)
3. [Puesta en marcha paso a paso](#3-puesta-en-marcha-paso-a-paso)
4. [Configuración de entorno (.env)](#4-configuración-de-entorno-env)
5. [La base de datos](#5-la-base-de-datos)
6. [Uso del sistema](#6-uso-del-sistema)
7. [Gestión de servicios](#7-gestión-de-servicios)
8. [Solución de problemas](#8-solución-de-problemas)

---

## 1. Arquitectura

El sistema se compone de **tres contenedores Docker** que se comunican entre sí:

```
                    ┌─────────────────────┐
                    │   Telegram (externo)│
                    └──────┬──────────────┘
                           │ fotos / mensajes
                           ▼
┌─────────────────────────────────────────────────┐
│  bot (scanshop-bot)                             │
│  Puerto: - (solo salida a Telegram)             │
│  Imagen: Dockerfile.bot                         │
│  Inicio: /app/docker/start-bot.sh → bot.py      │
└──────┬────────────────────────────────────┬─────┘
       │ HTTP (envía foto)                  │ SQLite
       ▼                                    ▼
┌──────────────────┐              ┌──────────────────┐
│  ocr             │              │  web             │
│  (scanshop-ocr)  │              │  (scanshop-web)  │
│  Puerto: 5000    │              │  Puerto: 5001    │
│  Flask + EasyOCR │              │  Dashboard Flask │
└──────────────────┘              └──────────────────┘
       │                                    │
       └────────── SQLite ──────────────────┘
                      │
                      ▼
          ┌──────────────────────┐
          │  Named Volume        │
          │  scanshop_data       │
          │  /data/scanshop.db   │
          └──────────────────────┘
```

### Servicios

| Servicio | Dockerfile | Rol |
|---|---|---|
| `ocr` | `Dockerfile.ocr` | API REST con EasyOCR. Recibe una imagen, devuelve JSON con proveedor, fecha, importe y texto extraído |
| `web` | `Dockerfile.web` | Dashboard web Flask. Muestra tickets, permite filtrar y hacer consultas en lenguaje natural vía IA |
| `bot` | `Dockerfile.bot` | Bot de Telegram. Recibe fotos, las envía al OCR, permite editar campos y guarda en SQLite |

### Almacenamiento

- La base de datos SQLite vive en un **named volume de Docker** llamado `<proyecto>_scanshop_data` (ej. `isi-scanshop_sl_scanshop_data`).
- Los tres servicios montan este volumen en `/data` dentro del contenedor.
- La ruta se configura via `DB_PATH` (defecto: `/data/scanshop.db`).
- SQLite se abre con `PRAGMA journal_mode=WAL;` para permitir acceso concurrente entre web y bot.

---

## 2. Requisitos

- **Docker** (Engine 24+ o Docker Desktop)
- **Git**
- **Token de Bot de Telegram** (crea uno en [@BotFather](https://t.me/BotFather))
- (Opcional) API key de OpenAI / Gemini / Claude para consultas en lenguaje natural

---

## 3. Puesta en marcha paso a paso

### 3.1 Clonar el repositorio

```bash
git clone <url-del-repo>
cd isi-ScanShop_SL/src
```

### 3.2 Crear el archivo `.env`

```bash
cp .env.example .env
```

Abre `.env` con cualquier editor y completa al menos el token de Telegram:

```ini
TELEGRAM_TOKEN=your_telegram_token_here
```

Sin este token el bot arranca pero se queda en pausa (`tail -f /dev/null`).

### 3.3 Construir las imágenes

> [!NOTE]
> Desde isi-ScanShop_SL/src, si quiere, puede realizar `make setup` y luego `make run` y el sistema arrancara automáticamente. Sin embargo para cualquier duda o modificación que se quiera realizar se aconseja mirar la guia. Si lo hace, salte hasta el apartado 6: [Uso del sistema](#6-uso-del-sistema)

```bash
docker compose build
```

Esto construye tres imágenes (`ocr`, `web`, `bot`) a partir de los Dockerfiles del proyecto.

La primera vez tarda varios minutos porque:
- Descarga las imágenes base de Python 3.12-slim
- Instala dependencias Python (EasyOCR, Flask, Telegram bot, etc.)
- EasyOCR descarga sus modelos de reconocimiento al arrancar

### 3.4 Arrancar todos los servicios

```bash
docker compose up -d
```

Verifica que los tres contenedores están corriendo:

```bash
docker compose ps
```

Salida esperada:

```
NAME           IMAGE                 COMMAND                  SERVICE   STATUS
scanshop-bot   isi-scanshop_sl-bot   "/app/docker/bootstr…"   bot       Up
scanshop-ocr   isi-scanshop_sl-ocr   "/app/docker/bootstr…"   ocr       Up
scanshop-web   isi-scanshop_sl-web   "/app/docker/bootstr…"   web       Up
```

### 3.5 Acceder al sistema

| Servicio | URL |
|---|---|
| Dashboard web | http://localhost:5001 |
| API OCR | http://localhost:5000 |
| Bot de Telegram | Abre el chat con tu bot en Telegram y escribe `/start` |

---

## 4. Configuración de entorno (.env)

El archivo `.env` se usa con un doble propósito:
1. **Docker Compose** lo lee para interpolar variables en `docker-compose.yml` (ej. `${DB_PATH:-/data/scanshop.db}`)
2. Se pasa como `env_file` a cada contenedor para que las aplicaciones Python las reciban via `os.environ.get()`

### Variables disponibles

| Variable | Defecto | Obligatoria | Descripción |
|---|---|---|---|
| `DB_PATH` | `/data/scanshop.db` | No | Ruta del archivo SQLite dentro del contenedor. Apunta siempre dentro de `/data` (el named volume) |
| `TELEGRAM_TOKEN` | — | **Sí** | Token del bot de Telegram (@BotFather) |
| `OCR_API_URL` | `http://ocr:5000/ocr` | No | URL del servicio OCR dentro de Docker. No tocar a menos que cambies el puerto del OCR |
| `OCR_PORT` | `5000` | No | Puerto del servicio OCR hacia el host |
| `WEB_PORT` | `5001` | No | Puerto del dashboard web hacia el host |
| `LLM_PROVIDER` | — | No | Proveedor de IA para consultas: `openai`, `gemini` o `claude` |
| `LLM_API_KEY` | — | No | API key del proveedor de IA |
| `LLM_BASE_URL` | — | No | URL base de la API del proveedor |
| `LLM_MODEL` | — | No | Nombre del modelo (ej. `gpt-4o`, `gemini-2.5-flash`) |

### Ejemplo mínimo funcional

```ini
TELEGRAM_TOKEN=your_telegram_token_here
OCR_API_URL=http://ocr:5000/ocr
```

### Ejemplo con IA para consultas en lenguaje natural

```ini
TELEGRAM_TOKEN=your_telegram_token_here
OCR_API_URL=http://ocr:5000/ocr

LLM_PROVIDER=
LLM_API_KEY=
LLM_BASE_URL=
LLM_MODEL=
```

---

## 5. La base de datos

### 5.1 Dónde está

La DB no está en tu disco directamente. Docker la guarda dentro de un **named volume**:

```bash
docker volume ls | grep scanshop
# local     isi-scanshop_sl_scanshop_data
```

El volumen se monta en `/data` dentro de cada contenedor. Todos los servicios (`ocr`, `web`, `bot`) ven el mismo archivo.

### 5.2 Primera ejecución

Al arrancar cada contenedor, `bootstrap.sh`:

1. Comprueba si existe el archivo en `$DB_PATH`
2. Si no existe, lo crea vacío con `touch`
3. Verifica permisos de escritura
4. Ejecuta la aplicación

El bot, al iniciar, llama a `init_db()` que crea las tablas (`users`, `tickets`) con `CREATE TABLE IF NOT EXISTS` y activa `PRAGMA journal_mode=WAL;`.

### 5.3 Ver el contenido

```bash
docker compose exec web sqlite3 "$DB_PATH" "SELECT * FROM tickets;"
```

O desde Python:

```bash
docker compose exec web python -c "
import os, sqlite3
db = os.environ['DB_PATH']
conn = sqlite3.connect(db)
for row in conn.execute('SELECT id, vendor, total_amount, ticket_date FROM tickets'):
    print(row)
"
```

### 5.4 Hacer backup

```bash
# Crear backup del volumen a un archivo local
docker run --rm -v isi-scanshop_sl_scanshop_data:/data -v $(pwd):/backup alpine cp /data/scanshop.db /backup/mi_backup.db
```

### 5.5 Restaurar un backup

```bash
# Parar servicios
docker compose down

# Copiar backup al volumen
docker run --rm \
  -v isi-scanshop_sl_scanshop_data:/data \
  -v $(pwd)/mi_backup.db:/restore.db:ro \
  alpine sh -c 'cp /restore.db /data/scanshop.db && chown 1000:1000 /data/scanshop.db'

# Arrancar de nuevo
docker compose up -d
```

### 5.6 Usar una base de datos distinta

#### Opción A: Reemplazar el archivo dentro del volumen

```bash
docker compose down
docker run --rm \
  -v isi-scanshop_sl_scanshop_data:/data \
  -v /ruta/a/mi_otra.db:/nueva.db:ro \
  alpine sh -c 'cp /nueva.db /data/scanshop.db && chown 1000:1000 /data/scanshop.db'
docker compose up -d
```

#### Opción B: Usar otro nombre de archivo

Cambia en `.env`:

```ini
DB_PATH=/data/mi_otra_base.db
```

El volumen sigue siendo el mismo, bootstrap.sh creará el archivo nuevo si no existe.

#### Opción C: Usar un volumen completamente distinto

Edita `docker-compose.yml` para los tres servicios:

```yaml
volumes:
  - otro_volumen_nuevo:/data
```

Y añade al final:

```yaml
volumes:
  otro_volumen_nuevo:
```

Luego:

```bash
docker compose down
docker compose up -d
```

### 5.7 Empezar de cero (DB vacía)

```bash
docker compose down
docker volume rm isi-scanshop_sl_scanshop_data
docker compose up -d
```

Al arrancar, bootstrap.sh creará una DB vacía y el bot la inicializará con las tablas.

---

## 6. Uso del sistema

### 6.1 Escanear un ticket desde Telegram

1. Abre Telegram y busca tu bot
2. Escribe `/start`
3. Envía una foto de un ticket
4. El bot responde con los datos detectados (comercio, fecha, importe)
5. Puedes editar campos con los botones inline
6. Pulsa **✅ Guardar Ticket** para almacenarlo

### 6.2 Ver tickets en el dashboard

Abre http://localhost:5001 en el navegador.

- Filtros por fecha (semana, mes, año)
- Filtros por precio mínimo/máximo
- Ordenación por fecha o importe
- Clic en un ticket para ver detalle con la imagen original

### 6.3 Consultas en lenguaje natural (IA)

Si configuraste `LLM_PROVIDER`/`LLM_API_KEY`/`LLM_BASE_URL`/`LLM_MODEL` en el `.env`, puedes escribir preguntas como:

- "¿Cuánto he gastado este mes?"
- "Dime los 5 tickets más caros"
- "¿Qué días compré en Mercadona?"

El sistema convierte la pregunta a SQL seguro (solo SELECT), lo ejecuta contra la base de datos y muestra los resultados.

---

## 7. Gestión de servicios

### Comandos básicos

```bash
# Construir imágenes
docker compose build

# Arrancar todo en segundo plano
docker compose up -d

# Ver logs de todos los servicios
docker compose logs -f

# Ver logs de un servicio concreto
docker compose logs -f bot

# Parar servicios (sin borrar volúmenes)
docker compose down

# Parar y borrar volúmenes (¡pierdes la DB!)
docker compose down --volumes

# Reconstruir y arrancar
docker compose up -d --build

# Ejecutar un comando en un contenedor en ejecución
docker compose exec web ls -la /data/

# Ejecutar un comando en un contenedor nuevo (basado en la imagen)
docker compose run --rm bot python -c "print('hola')"

# Ver el estado
docker compose ps
```

### Orden de arranque

`web` y `bot` tienen `depends_on: ocr`, lo que garantiza que el contenedor OCR arranque antes. Sin embargo, el OCR necesita tiempo para descargar los modelos de EasyOCR la primera vez. Los logs mostrarán:

```
scanshop-ocr | [OCR] Downloading recognition model, please wait...
```

Hasta que no termine, el OCR no aceptará peticiones. El bot reintentará automáticamente.

### Puertos

| Servicio | Puerto interno (contenedor) | Puerto host (por defecto) | Variable |
|---|---|---|---|
| ocr | 5000 | 5000 | `OCR_PORT` |
| web | 5001 | 5001 | `WEB_PORT` |
| bot | — | — | — |

---

## 8. Solución de problemas

### 8.1 El contenedor OCR no arranca

**Síntoma:** `scanshop-ocr` se reinicia constantemente.  
**Causa:** EasyOCR no puede descargar los modelos (HTTP 502, sin conexión).

```bash
docker compose logs ocr
# ... HTTP Error 502: Bad Gateway
```

**Solución:** Reintenta más tarde o asegura conexión a internet. Es un problema transitorio del CDN de EasyOCR.

### 8.2 El dashboard no muestra tickets nuevos

**Síntoma:** La web muestra tickets antiguos pero los nuevos del bot no aparecen.  
**Causa:** web y bot están usando archivos DB distintos (cada contenedor tiene su propia copia).

**Verificación:**

```bash
docker compose exec web ls -la /data/scanshop.db
docker compose exec bot ls -la /data/scanshop.db
```

Si los tamaños o timestamps difieren, no están compartiendo el mismo archivo.

**Solución:** Asegúrate de que `DB_PATH` en `.env` está configurado a `/data/scanshop.db`, y que los tres servicios montan el mismo named volume.

### 8.3 El bot dice "Token no configurado"

**Síntoma:** El contenedor bot arranca pero no responde en Telegram.  
**Causa:** `TELEGRAM_TOKEN` no está definido o tiene el valor por defecto.

```bash
docker compose logs bot
# [bot] TELEGRAM_TOKEN no configurado. Servicio de bot desactivado.
```

**Solución:** Revisa `.env` y asegúrate de que `TELEGRAM_TOKEN` tiene un token real. Luego reinicia:

```bash
docker compose up -d --force-recreate bot
```

### 8.4 Error de permisos en /data

**Síntoma:** bootstrap.sh lanza error de permisos.  
**Causa:** El named volume se creó con permisos de root.

**Solución:** Borra el volumen y deja que Docker lo reciree desde la imagen:

```bash
docker compose down
docker volume rm isi-scanshop_sl_scanshop_data
docker compose up -d
```

### 8.5 Quiero cambiar el puerto del web o del OCR

Edita `.env`:

```ini
WEB_PORT=8080
OCR_PORT=9090
```

Luego:

```bash
docker compose up -d
```

### 8.6 ¿Dónde está el archivo .db en mi disco?

Con named volumes de Docker, el archivo está en `/var/lib/docker/volumes/` (Linux) o en la máquina virtual de Docker (Windows/Mac). No lo toques directamente. Usa los comandos de backup/restauración de la [sección 5](#5-la-base-de-datos).

---

## Apéndice A: Estructura del proyecto

```
isi-ScanShop_SL/
├── .env                  # Configuración (NO subir a git)
├── .env.example          # Plantilla para .env
├── docker-compose.yml    # Orquestación de los 3 servicios
├── Makefile              # Atajos de comandos
│
├── Dockerfile.ocr        # Imagen del servicio OCR
├── Dockerfile.web        # Imagen del dashboard web
├── Dockerfile.bot        # Imagen del bot de Telegram
│
├── docker/
│   ├── bootstrap.sh      # Script de entrada: prepara DB y ejecuta la app
│   └── start-bot.sh      # Arranque condicional del bot (valida token)
│
├── Backend/              # Código del OCR
│   ├── OCR.py            # API REST con EasyOCR
│   ├── test_ocr.py
│   ├── test_api.py
│   └── requirements-ocr.txt
│
├── Web/                  # Dashboard web
│   ├── app.py            # Aplicación Flask
│   ├── templates/        # Plantillas Jinja2
│   ├── static/           # CSS/JS
│   └── requirements-web.txt
│
├── Bot/                  # Bot de Telegram
│   ├── bot.py            # Lógica del bot (conversación, callbacks)
│   ├── db.py             # Acceso a SQLite (init_db, save_user, save_ticket)
│   ├── geolocation.py    # Extracción de GPS de fotos
│   └── requirements-bot.txt
│
├── config.ini.example    # Config secundaria (no esencial con Docker)
└── runtime/              # Antigua ubicación de DB (obsoleto con named volumes)
```
