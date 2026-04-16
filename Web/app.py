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
config.read(os.path.join(os.path.dirname(__file__), "..", "config.ini"))

load_dotenv(os.path.expanduser(config["paths"]["env_path"]))
DB_PATH = os.path.expanduser(config["paths"]["db_path"])

app = Flask(__name__)


# --- DB ---
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# --- PROMPT IA ---
def build_nl_to_sql_prompt(user_query: str) -> str:
    return f"""
Eres un asistente que convierte consultas en lenguaje natural a SQL para SQLite.

Devuelve EXCLUSIVAMENTE JSON:
{{"sql": "SELECT ..."}}

Reglas:
- SOLO SELECT
- Prohibido INSERT, UPDATE, DELETE, DROP, ALTER, PRAGMA
- Sin explicaciones
- Sin markdown
- Usa solo estas tablas

Tabla users:
- id
- telegram_user_id
- username
- first_name
- last_name

Tabla tickets:
- id
- user_id
- ocr_text
- total_amount
- currency
- ticket_date
- vendor
- image
- created_at
- updated_at
- city
- country

Relación:
tickets.user_id = users.id

Consulta:
{user_query}
""".strip()


# --- IA ---
def call_ai_for_sql(user_query: str) -> str:
    api_key = os.getenv("LLM_API_KEY", "").strip()
    base_url = os.getenv("LLM_BASE_URL", "").strip()
    model = os.getenv("LLM_MODEL", "").strip()

    if not api_key:
        raise ValueError("Falta LLM_API_KEY en el .env")
    if not base_url:
        raise ValueError("Falta LLM_BASE_URL en el .env")
    if not model:
        raise ValueError("Falta LLM_MODEL en el .env")

    prompt = build_nl_to_sql_prompt(user_query)

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "Generas SQL segura para SQLite."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    response = requests.post(base_url, headers=headers, json=payload, timeout=30)
    response.raise_for_status()

    data = response.json()

    try:
        content = data["choices"][0]["message"]["content"].strip()
    except Exception:
        raise ValueError(f"Respuesta IA inesperada: {data}")

    # limpieza
    if content.startswith("```"):
        content = content.replace("```json", "").replace("```", "").strip()

    parsed = json.loads(content)
    return parsed.get("sql", "").strip()


# --- VALIDACIÓN ---
def validate_sql(sql: str):
    sql_clean = sql.strip().lower()

    if not sql_clean:
        return False, "SQL vacía"

    if not sql_clean.startswith("select"):
        return False, "Solo SELECT permitido"

    forbidden = [
        "insert", "update", "delete", "drop", "alter",
        "truncate", "pragma", "attach", "detach"
    ]

    for word in forbidden:
        if re.search(rf"\b{word}\b", sql_clean):
            return False, f"Operación prohibida: {word}"

    if "tickets" not in sql_clean and "users" not in sql_clean:
        return False, "Tablas no permitidas"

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
            error="No hay base de datos",
            tickets=[],
            filters={},
            custom_result=None,
            custom_columns=[],
            custom_query="",
            generated_sql=""
        )

    query = """
        SELECT t.id, t.total_amount, t.currency, t.ticket_date,
               t.vendor, t.city, t.country, u.first_name
        FROM tickets t
        LEFT JOIN users u ON t.user_id = u.id
        ORDER BY t.ticket_date DESC
    """

    conn = get_db_connection()
    tickets = conn.execute(query).fetchall()
    conn.close()

    return render_template(
        'index.html',
        tickets=tickets,
        filters={},
        custom_result=None,
        custom_columns=[],
        custom_query="",
        generated_sql=""
    )


# --- CONSULTA IA ---
@app.route('/consulta-personalizada', methods=['POST'])
def consulta_personalizada():
    consulta = request.form.get('consulta_personalizada', '').strip()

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
            filters={},
            custom_result=None,
            custom_columns=[],
            custom_query="",
            generated_sql=""
        )

    try:
        sql = call_ai_for_sql(consulta)

        valid, err = validate_sql(sql)
        if not valid:
            return render_template(
                'index.html',
                error=err,
                tickets=tickets,
                filters={},
                custom_result=None,
                custom_columns=[],
                custom_query=consulta,
                generated_sql=sql
            )

        columns, rows = run_dynamic_query(sql)

        return render_template(
            'index.html',
            tickets=tickets,
            filters={},
            custom_result=rows,
            custom_columns=columns,
            custom_query=consulta,
            generated_sql=sql,
            error=None
        )

    except Exception as e:
        return render_template(
            'index.html',
            error=str(e),
            tickets=tickets,
            filters={},
            custom_result=None,
            custom_columns=[],
            custom_query=consulta,
            generated_sql=""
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
    app.run(host='0.0.0.0', port=5001, debug=True)