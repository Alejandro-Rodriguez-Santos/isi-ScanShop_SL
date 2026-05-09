# Sprint 3 Integración de Sistemas Informáticos
- Integrantes: DENÍS ALBERCA GARCÍA, ALEJANDRO RODRÍGUEZ SANTOS, RAFAEL GARCÍA SÁNCHEZ

# ScanShop: Asistente Inteligente de Gastos y OCR

![](media/OCR.png)

ScanShop es un sistema completo de gestión de gastos diseñado en torno a un **Bot interactivo de Telegram**. Su objetivo principal es recibir fotografías de tus recibos o tickets de compra, extraer automáticamente métricas vitales (fecha, importe total y comercio) usando un motor **OCR avanzado**, y almacenarlo todo en una base de datos local SQLite manteniendo siempre copias de las imágenes de respaldo.

Además, incluye un **Dashboard Web** en el que podrás visualizar la totalidad de tus tickets documentados, ordenarlos y filtrar tus gastos históricos.

![](media/dashboard.png)

---

## Arquitectura del Proyecto

1. **Telegram Bot (`Bot/`)**: La interfaz principal. Conversa con el usuario, recibe fotografías, parsea de forma segura los metadatos GPS ocultos en las capturas (Ciudad/País), y delega el reconocimiento de formato al OCR. Además, permite al usuario editar textualmente o refinar los campos sospechosos leídos por la IA antes de guardarlos.
2. **Motor OCR API (`Backend/`)**: Un microservicio REST desarrollado en Flask que encapsula una red neuronal `EasyOCR`. Recibe las imágenes y aplica expresiones regulares heurísticas (Regex) robustas y personalizadas para recibos en Español aislando el *Total*, la *Fecha* estandarizada y el *Proveedor*.
3. **Web Dashboard (`Web/`)**: Una aplicación nativa desarrollada bajo Jinja2 capaz de comunicarse activamente con la base de datos para pintar el listado global de tickets extraídos.

---

## Quickstart (Docker)

> **Requisito:** Tener instalado [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows/Mac) o [Docker Engine](https://docs.docker.com/engine/install/) (Linux).

```bash
git clone <url-del-repo>
cd isi-ScanShop_SL
cp .env.example .env
```

Abre `.env` y rellena tu token de Telegram (y opcionalmente las claves de IA):

```ini
TELEGRAM_TOKEN=tu_token_aqui
LLM_PROVIDER=openai           # opcional
LLM_API_KEY=tu_api_key_aqui   # opcional
LLM_MODEL=gpt-4o
```

```bash
make setup      # Construye las imágenes Docker
make run-all    # Arranca todos los servicios
```

> [!NOTE]
> En caso de no tener una BD en `runtime/`, se creara una automáticamente vacía para poder empezar a poner datos

La primera vez tarda unos minutos descargando los modelos de OCR. Finalmente todo está listo en:

- Web → http://localhost:5001
- OCR → http://localhost:5000

---

## Uso

### Paso 1: Digitaliza tus tickets con tu Teléfono
1. Abre tu Telegram.
2. Comienza un chat directo con tu Bot o pulsa `/start`.
3. Haz una fotografía a un recibo físico y propónselo en el chat.
4. El bot analizará el recibo. Te notificará de las detecciones numéricas por chat. Puedes alterar el país, la moneda o el precio presionando los **botones Inline**. Solo se enviarán al almacén local cuando pulses "Guardar Ticket".

### Paso 2: Panel de mandos y Filtros
Con los servidores activos, la aplicación Web se sirve mediante tu propio ordenador. Dirígete a tu navegador habitual:
**Visita [http://localhost:5001](http://localhost:5001)**

Aquí podrás recuperar el histórico gráfico de cada ticket junto a sus metadatos, aplicando filtros como *Búsquedas Este Año*, u ordenanzas *Asignando Mayor a Menor coste*.

También se ofrece un sistema de peticiones en lenguaje natural (si configuraste `LLM_*`), procesado por IA para realizar consultas SQL dinámicas.

---

## Makefile

| Target | Descripción |
|---|---|
| `make setup` | Construye las imágenes Docker |
| `make run` | Levanta los servicios sin rebuild |
| `make run-all` | Construye (si hace falta) y levanta todos los servicios |
| `make test` | Ejecuta tests unitarios dentro del contenedor OCR |
| `make clean` | Elimina contenedores e imágenes Docker (`runtime/` intacto) |
| `make db-backup` | Crea un backup de la DB en `runtime/backups/` |
| `make db-restore FILE=ruta` | Restaura un archivo `.db` a `runtime/scanshop.db` |

---

## Base de Datos

La base de datos SQLite está montada directamente desde tu sistema de archivos en `runtime/scanshop.db`.

| Archivo | Contenido |
|---|---|
| `runtime/scanshop.db` | Base de datos SQLite con tickets y usuarios |
| `runtime/.env` | Variables de entorno copiadas desde el contenedor (se regenera sola) |

Puedes manipularla directamente sin necesidad de comandos Docker especiales:

```bash
# Inspeccionar tickets
sqlite3 runtime/scanshop.db "SELECT * FROM tickets;"

# Crear backup manual
make db-backup

# Restaurar una DB externa (de un colega, backup, etc.)
make db-restore FILE=~/Descargas/mis_tickets.db
```

Si pones tu propia DB en `runtime/scanshop.db` antes de arrancar, Docker la usará directamente. Al arrancar, `bootstrap.sh` ve que ya existe y no la sobrescribe.

---

## Limpieza

Para eliminar contenedores e imágenes Docker (los datos en `runtime/` se conservan):

```bash
make clean
```

Para eliminar también la base de datos y empezar de cero:

```bash
rm runtime/scanshop.db
make run-all   # bootstrap.sh creará una DB vacía nueva
```
