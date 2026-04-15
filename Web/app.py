import os
import sqlite3
import configparser
from flask import Flask, render_template, Response, request
from dotenv import load_dotenv

config = configparser.ConfigParser()
config.read(os.path.join(os.path.dirname(__file__), "..", "config.ini"))
load_dotenv(os.path.expanduser(config["paths"]["env_path"]))
DB_PATH = os.path.expanduser(config["paths"]["db_path"])

app = Flask(__name__)


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route('/')
def index():
    if not os.path.exists(DB_PATH):
        return render_template(
            'index.html',
            error="No se ha encontrado la base de datos.",
            tickets=[], filters={}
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

    # Date filtering
    try:
        if date_filter == 'this_week':
            query += " AND t.ticket_date >= date('now', '-7 days')"
        elif date_filter == 'this_month':
            query += " AND t.ticket_date >= date('now', 'start of month')"
        elif date_filter == 'this_year':
            query += " AND t.ticket_date >= date('now', 'start of year')"
    except Exception:
        pass

    # Price filtering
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

    # Sorting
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
        tickets = []  # Failsafe
    conn.close()

    filters = {
        'date_filter': date_filter,
        'min_price': min_price,
        'max_price': max_price,
        'sort_by': sort_by
    }

    return render_template('index.html', tickets=tickets, filters=filters)


@app.route('/ticket/<int:ticket_id>')
def ticket_detail(ticket_id):
    conn = get_db_connection()
    ticket = conn.execute(
        'SELECT * FROM tickets WHERE id = ?', (ticket_id,)).fetchone()

    if ticket is None:
        conn.close()
        return "Ticket no encontrado.", 404

    user = conn.execute('SELECT * FROM users WHERE id = ?',
                        (ticket['user_id'],)).fetchone()
    conn.close()

    return render_template('ticket.html', ticket=ticket, user=user)


@app.route('/image/<int:ticket_id>')
def serve_image(ticket_id):
    conn = get_db_connection()
    ticket = conn.execute(
        'SELECT image FROM tickets WHERE id = ?', (ticket_id,)).fetchone()
    conn.close()

    if ticket is None or ticket['image'] is None:
        return "Imagen de ticket no encontrada.", 404

    return Response(ticket['image'], mimetype='image/jpeg')


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)
