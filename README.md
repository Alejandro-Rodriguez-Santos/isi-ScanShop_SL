# Sprint 2 Integración de Sistemas Informáticos
# Integrantes: DENÍS ALBERCA GARCÍA, ALEJANDRO RODRÍGUEZ SANTOS, RAFAEL GARCÍA SÁNCHEZ


# ScanShop: Asistente Inteligente de Gastos y OCR

ScanShop es un sistema completo de gestión de gastos diseñado en torno a un **Bot interactivo de Telegram**. Su objetivo principal es recibir fotografías de tus recibos o tickets de compra, extraer automáticamente métricas vitales (fecha, importe total y comercio) usando un motor **OCR avanzado**, y almacenarlo todo en una base de datos local SQLite manteniendo siempre copias de las imágenes de respaldo.

Además, incluye un **Dashboard Web** en el que podrás visualizar la totalidad de tus tickets documentados, ordenarlos y filtrar tus gastos históricos.

---

## Arquitectura del Proyecto

El proyecto está diseñado de forma altamente desacoplada y modular. Se divide en 3 componentes principales que operan autónomamente pero a su vez en perfecta armonía:

1. **Telegram Bot (`Bot/`)**: La interfaz principal. Conversa con el usuario, recibe fotografías, parsea de forma segura los metadatos GPS ocultos en las capturas (Ciudad/País), y delega el reconocimiento de formato al OCR. Además, permite al usuario editar textualmente o refinar los campos sospechosos leídos por la IA antes de guardarlos.
2. **Motor OCR API (`Backend/`)**: Un microservicio REST desarrollado en Flask que encapsula una red neuronal `EasyOCR`. Recibe las imágenes y aplica expresiones regulares heurísticas (Regex) robustas y personalizadas para recibos en Español aislando el *Total*, la *Fecha* estandarizada y el *Proveedor*.
3. **Web Dashboard (`Web/`)**: Una aplicación nativa desarrollada bajo Jinja2 capaz de comunicarse activamente con la base de datos para pintar el listado global de tickets extraídos.

---
## Guía de Usuario / Cómo Usarlo

Para darle vida a los servidores tras la compilación exitosa, lanza la simulación matricial completa encadenando el OCR, el Dashboard Web y la API de Telegram con el siguiente comando:

```bash
make run-all
```

*Podrás apagar todos los terminales y sus servicios simultáneamente pulsando la combinación `Ctrl+C` en este mismo terminal.*

### Paso 1: Digitaliza tus tickets con tu Teléfono
1. Abre tu Telegram.
2. Comienza un chat directo con tu Bot o pulsa `/start`.
3. Haz una fotografía a un recibo físico y propónselo en el chat.
   > **Pro-Tip de Geolocalización (EXIF):** La mayoría de las veces, Telegram borra y censura intencionalmente los datos del GPS de toda fotografía enviada en un chat para mantener la privacidad. Si deseas que ScanShop localice tu ticket automáticamente y establezca la Ciudad y País en la base de datos, envía la fotografía marcando la cruz inferior y especificando adjuntarla como **"Documento/Archivo"** en tu Teléfono u Ordenador (*Send as File*).
> [!warning] Advertencia
> Esta funcion aun no esta implementada, es decir, si pasas una foto como documento, el bot no podrá extraer la información
4. El bot analizará el recibo. Te notificará de las detecciones numéricas por chat. Puedes alterar el país, la moneda o el precio presionando los **botones Inline**. Solo se enviarán al almacén local cuando pulses "Guardar Ticket".

### Paso 2: Panel de mandos y Filtros
Con los servidores activos, la aplicación Web se sirve mediante tu propio ordenador. Dirígete a tu navegador habitual:
👉 **Visita [http://localhost:5001](http://localhost:5001)**

Aquí observarás un sistema filtrado acristalado donde podrás recuperar el histórico gráfico de cada ticket junto a sus metadatos sin compresión, aplicando filtros como *Búsquedas Este Año*, u ordenanzas *Asignando Mayor a Menor coste*.

---
### Limpieza de Memoria y Reseteo
En cualquier momento puedes borrar las librerías cacheadas pesadas sin alterar tus registros privados lanzando el comando final de utilidad:
```bash
make clean
```

### Anotaciones adicionales
Al hacer make setup, se descarga todo el OCR, por lo tanto la duración de la descarga no es instantánea y es normal que descarga se demora unos minutos.

---

### Ejecución recomendada con Docker

El proyecto está preparado para ejecutarse mediante Docker, lo que permite levantar todos los servicios sin necesidad de instalar dependencias manualmente en el sistema.

**Requisito:** Tener instalado [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows/Mac) o [Docker Engine](https://docs.docker.com/engine/install/) (Linux).

#### Primera ejecución

```bash
git clone <url-del-repo>
cd isi-ScanShop_SL
cp .env.example .env
```

Abre `.env` y rellena tus API keys:

```ini
TELEGRAM_TOKEN=tu_token_aqui
LLM_PROVIDER=openai
LLM_API_KEY=tu_api_key_aqui
LLM_MODEL=gpt-4o

#No tocar estas dos líneas
DB_PATH=/app/runtime/scanshop.db
OCR_API_URL=http://ocr:5000/ocr
```

```bash
docker compose up --build
```

La primera vez tarda unos minutos descargando los modelos de OCR. Cuando veas `EasyOCR reader ready!` en los logs, todo está listo en:
- Web → http://localhost:5001
- OCR → http://localhost:5000

#### Arranque limpio (si algo falla)
```bash
docker compose down -v
docker compose up --build
```