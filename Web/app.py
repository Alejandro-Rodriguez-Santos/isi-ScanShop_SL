import os
import re
import json
import sqlite3
import configparser
import requests
from flask import Flask, render_template, Response, request
from dotenv import load_dotenv

# --- CONFIG ---
config = configparser.ConfigParser()
config.read(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config.ini"))

load_dotenv(os.path.expanduser(config.get("paths", "env_path", fallback="/app/runtime/.env")))
DB_PATH = os.path.expanduser(config.get("paths", "db_path", fallback="/app/runtime/scanshop.db"))
app = Flask(__name__)


# --- DB ---
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# --- PROMPT IA ---
def build_nl_to_sql_prompt(user_query: str) -> str:
    return f"""
Convierte esta petición a SQL SQLite.

Responde SOLO JSON:
{{"sql":"SELECT ..."}}

Reglas:
- Solo SELECT.
- Prohibido: INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, PRAGMA.
- Sin markdown ni explicación.
- Tablas permitidas:
  users(id, telegram_user_id, username, first_name, last_name)
  tickets(id, user_id, ocr_text, total_amount, currency, ticket_date, vendor, image, created_at, updated_at, city, country)
- Relación: tickets.user_id = users.id.
- Para listar/ver/buscar tickets concretos, devuelve estos campos:
  t.id, t.vendor, t.ticket_date, t.city, t.country, t.total_amount, t.currency, u.first_name
- Para totales, medias, conteos o rankings, devuelve solo lo necesario.
- Usa alias claros: id, vendor, ticket_date, city, country, total_amount, currency, first_name.

Petición:
{user_query}
""".strip()


# --- IA ---
def extract_sql_from_text(content: str) -> str:
    content = content.strip()

    if content.startswith("```"):
        content = (
            content.replace("```json", "")
            .replace("```sql", "")
            .replace("```", "")
            .strip()
        )

    try:
        parsed = json.loads(content)
        if isinstance(parsed, dict):
            return parsed.get("sql", "").strip()
    except json.JSONDecodeError:
        pass

    return content.strip()


def call_openai(prompt: str, api_key: str, base_url: str, model: str) -> str:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "Generas SQL segura para SQLite y respondes solo JSON."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0,
    }

    response = requests.post(base_url, headers=headers, json=payload, timeout=30)
    response.raise_for_status()
    data = response.json()

    try:
        content = data["choices"][0]["message"]["content"]
    except Exception as exc:
        raise ValueError(f"Respuesta inesperada de OpenAI: {data}") from exc

    return extract_sql_from_text(content)


def call_gemini(prompt: str, api_key: str, base_url: str, model: str) -> str:
    url = f"{base_url}/models/{model}:generateContent?key={api_key}"

    headers = {
        "Content-Type": "application/json",
    }

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0,
            "maxOutputTokens": 300
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
    except requests.exceptions.RequestException as exc:
        raise ValueError("No se ha podido conectar con Gemini. Revisa tu conexión o inténtalo de nuevo.") from exc

    if response.status_code == 503:
        raise ValueError("Gemini está temporalmente no disponible. Inténtalo de nuevo en unos minutos.")

    if response.status_code == 429:
        raise ValueError("Has superado el límite de uso de Gemini. Espera un poco o revisa tu cuota.")

    if response.status_code == 404:
        raise ValueError("El modelo de Gemini configurado no existe o no está disponible para tu API key. Revisa el nombre del modelo y tu acceso.")

    if response.status_code == 400:
        raise ValueError("Gemini ha rechazado la petición. Revisa el modelo, la API key o el formato de la solicitud.")

    response.raise_for_status()
    data = response.json()

    try:
        content = data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as exc:
        raise ValueError("Gemini devolvió una respuesta inesperada.") from exc

    return extract_sql_from_text(content)


def call_claude(prompt: str, api_key: str, base_url: str, model: str) -> str:
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }

    payload = {
        "model": model,
        "max_tokens": 300,
        "temperature": 0,
        "system": "Generas SQL segura para SQLite y respondes solo JSON.",
        "messages": [
            {"role": "user", "content": prompt}
        ],
    }

    response = requests.post(base_url, headers=headers, json=payload, timeout=30)
    response.raise_for_status()
    data = response.json()

    try:
        blocks = data["content"]
        text_blocks = [b["text"] for b in blocks if b.get("type") == "text"]
        content = "\n".join(text_blocks).strip()
    except Exception as exc:
        raise ValueError(f"Respuesta inesperada de Claude: {data}") from exc

    return extract_sql_from_text(content)


def call_ai_for_sql(user_query: str) -> str:
    provider = os.getenv("LLM_PROVIDER", "").strip().lower()
    api_key = os.getenv("LLM_API_KEY", "").strip()
    base_url = os.getenv("LLM_BASE_URL", "").strip()
    model = os.getenv("LLM_MODEL", "").strip()

    if not provider:
        raise ValueError("Falta LLM_PROVIDER en el .env")
    if not api_key:
        raise ValueError("Falta LLM_API_KEY en el .env")
    if not base_url:
        raise ValueError("Falta LLM_BASE_URL en el .env")
    if not model:
        raise ValueError("Falta LLM_MODEL en el .env")

    prompt = build_nl_to_sql_prompt(user_query)

    if provider == "openai":
        return call_openai(prompt, api_key, base_url, model)

    if provider == "gemini":
        return call_gemini(prompt, api_key, base_url, model)

    if provider == "claude":
        return call_claude(prompt, api_key, base_url, model)

    raise ValueError(f"Proveedor no soportado: {provider}")


def validate_sql(sql: str):
    sql_clean = sql.strip().lower()

    if not sql_clean:
        return False, "La IA no devolvió ninguna consulta SQL."

    if not sql_clean.startswith("select"):
        return False, "Solo se permiten consultas SELECT."

    if "--" in sql_clean or "/*" in sql_clean or "*/" in sql_clean:
        return False, "No se permiten comentarios en la SQL."

    if sql_clean.count(";") > 1:
        return False, "No se permiten múltiples sentencias."

    forbidden = [
        "insert", "update", "delete", "drop", "alter",
        "truncate", "pragma", "attach", "detach", "replace",
        "create", "vacuum"
    ]

    for word in forbidden:
        if re.search(rf"\b{word}\b", sql_clean):
            return False, f"Operación no permitida detectada: {word}"

    allowed_tables = ["tickets", "users"]
    if not any(table in sql_clean for table in allowed_tables):
        return False, "La consulta no usa tablas permitidas."

    return True, None


# --- EJECUCIÓN ---
def run_dynamic_query(sql: str):
    conn = get_db_connection()
    try:
        cursor = conn.execute(sql)
        rows = cursor.fetchall()
        columns = [d[0] for d in cursor.description]
        return columns, rows
    finally:
        conn.close()


# --- INDEX ---
@app.route('/')
def index():
    if not os.path.exists(DB_PATH):
        return render_template(
            'index.html',
            error="No se ha encontrado la base de datos.",
            tickets=[],
            filters={},
            custom_result=None,
            custom_columns=[],
            custom_query="",
            generated_sql="",
            custom_result_is_tickets=False
        )

    date_filter = request.args.get('date_filter', 'all')
    min_price = request.args.get('min_price', '')
    max_price = request.args.get('max_price', '')
    sort_by = request.args.get('sort_by', 'date_desc')

    query = '''
        SELECT t.id, t.total_amount, t.currency, t.ticket_date, t.vendor, t.city, t.country, u.first_name, u.telegram_user_id
        FROM tickets t
        LEFT JOIN users u ON t.user_id = u.id
        WHERE 1=1
    '''
    params = []

    try:
        if date_filter == 'this_week':
            query += " AND t.ticket_date >= date('now', '-7 days')"
        elif date_filter == 'this_month':
            query += " AND t.ticket_date >= date('now', 'start of month')"
        elif date_filter == 'this_year':
            query += " AND t.ticket_date >= date('now', 'start of year')"
    except Exception:
        pass

    if min_price:
        try:
            query += " AND t.total_amount >= ?"
            params.append(float(min_price))
        except ValueError:
            pass
    if max_price:
        try:
            query += " AND t.total_amount <= ?"
            params.append(float(max_price))
        except ValueError:
            pass

    if sort_by == 'price_desc':
        query += " ORDER BY t.total_amount DESC"
    elif sort_by == 'price_asc':
        query += " ORDER BY t.total_amount ASC"
    elif sort_by == 'date_asc':
        query += " ORDER BY t.ticket_date ASC"
    else:
        query += " ORDER BY t.ticket_date DESC"

    conn = get_db_connection()
    try:
        tickets = conn.execute(query, params).fetchall()
    except sqlite3.OperationalError:
        tickets = []
    conn.close()

    filters = {
        'date_filter': date_filter,
        'min_price': min_price,
        'max_price': max_price,
        'sort_by': sort_by
    }

    return render_template(
        'index.html',
        tickets=tickets,
        filters=filters,
        custom_result=None,
        custom_columns=[],
        custom_query="",
        generated_sql="",
        custom_result_is_tickets=False
    )


# --- CONSULTA IA ---
@app.route('/consulta-personalizada', methods=['POST'])
def consulta_personalizada():
    consulta = request.form.get('consulta_personalizada', '').strip()

    date_filter = request.args.get('date_filter', 'all')
    min_price = request.args.get('min_price', '')
    max_price = request.args.get('max_price', '')
    sort_by = request.args.get('sort_by', 'date_desc')

    filters = {
        'date_filter': date_filter,
        'min_price': min_price,
        'max_price': max_price,
        'sort_by': sort_by
    }

    conn = get_db_connection()
    tickets = conn.execute("""
        SELECT t.id, t.total_amount, t.currency, t.ticket_date,
               t.vendor, t.city, t.country, u.first_name
        FROM tickets t
        LEFT JOIN users u ON t.user_id = u.id
        ORDER BY t.ticket_date DESC
    """).fetchall()
    conn.close()

    if not consulta:
        return render_template(
            'index.html',
            error="Escribe una consulta",
            tickets=tickets,
            filters=filters,
            custom_result=None,
            custom_columns=[],
            custom_query="",
            generated_sql="",
            custom_result_is_tickets=False
        )

    try:
        sql = call_ai_for_sql(consulta)

        valid, err = validate_sql(sql)
        if not valid:
            return render_template(
                'index.html',
                error=err,
                tickets=tickets,
                filters=filters,
                custom_result=None,
                custom_columns=[],
                custom_query=consulta,
                generated_sql=sql,
                custom_result_is_tickets=False
            )

        columns, rows = run_dynamic_query(sql)
        result_rows = [dict(row) for row in rows]
        normalized_columns = {column.lower() for column in columns}
        ticket_card_columns = {
            "id", "vendor", "ticket_date", "city",
            "country", "total_amount", "currency", "first_name"
        }
        custom_result_is_tickets = ticket_card_columns.issubset(normalized_columns)

        return render_template(
            'index.html',
            tickets=tickets,
            filters=filters,
            custom_result=result_rows,
            custom_columns=columns,
            custom_query=consulta,
            generated_sql=sql,
            custom_result_is_tickets=custom_result_is_tickets,
            error=None
        )

    except Exception as e:
        return render_template(
            'index.html',
            error=str(e),
            tickets=tickets,
            filters=filters,
            custom_result=None,
            custom_columns=[],
            custom_query=consulta,
            generated_sql="",
            custom_result_is_tickets=False
        )


@app.route('/consulta-personalizada', methods=['GET'])
def consulta_personalizada_get():
    date_filter = request.args.get('date_filter', 'all')
    min_price = request.args.get('min_price', '')
    max_price = request.args.get('max_price', '')
    sort_by = request.args.get('sort_by', 'date_desc')

    filters = {
        'date_filter': date_filter,
        'min_price': min_price,
        'max_price': max_price,
        'sort_by': sort_by
    }

    return render_template(
        'index.html',
        tickets=[],
        filters=filters,
        custom_result=None,
        custom_columns=[],
        custom_query="",
        generated_sql="",
        custom_result_is_tickets=False
    )


# --- DETALLE ---
@app.route('/ticket/<int:ticket_id>')
def ticket_detail(ticket_id):
    conn = get_db_connection()
    ticket = conn.execute(
        'SELECT * FROM tickets WHERE id = ?', (ticket_id,)
    ).fetchone()

    user = conn.execute(
        'SELECT * FROM users WHERE id = ?', (ticket['user_id'],)
    ).fetchone()

    conn.close()
    return render_template('ticket.html', ticket=ticket, user=user)


# --- IMAGEN ---
@app.route('/image/<int:ticket_id>')
def serve_image(ticket_id):
    conn = get_db_connection()
    ticket = conn.execute(
        'SELECT image FROM tickets WHERE id = ?', (ticket_id,)
    ).fetchone()
    conn.close()

    if ticket is None or ticket['image'] is None:
        return "Imagen no encontrada", 404

    return Response(ticket['image'], mimetype='image/jpeg')


# --- RUN ---
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=False)