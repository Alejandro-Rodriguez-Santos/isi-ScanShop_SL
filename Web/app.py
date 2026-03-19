import os
import sqlite3
from flask import Flask, render_template, Response
from dotenv import load_dotenv

load_dotenv()
DB_PATH = os.getenv("DB_PATH", "../Bot/scanshop.db")

app = Flask(__name__)

def get_db_connection():
    # Helper for unified connection returning dictionary-like rows
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    if not os.path.exists(DB_PATH):
         return render_template(
             'index.html', 
             error="No se ha encontrado la base de datos. Pídele al Bot de Telegram desde tu teléfono que escanee alguna foto primero.", 
             tickets=[]
         )
    
    conn = get_db_connection()
    tickets = conn.execute('''
        SELECT t.id, t.total_amount, t.currency, t.ticket_date, t.vendor, u.first_name, u.telegram_user_id
        FROM tickets t
        LEFT JOIN users u ON t.user_id = u.id
        ORDER BY t.created_at DESC
    ''').fetchall()
    conn.close()
    
    return render_template('index.html', tickets=tickets)

@app.route('/ticket/<int:ticket_id>')
def ticket_detail(ticket_id):
    conn = get_db_connection()
    ticket = conn.execute('SELECT * FROM tickets WHERE id = ?', (ticket_id,)).fetchone()
    
    if ticket is None:
        conn.close()
        return "Ticket no encontrado.", 404
    
    user = conn.execute('SELECT * FROM users WHERE id = ?', (ticket['user_id'],)).fetchone()
    conn.close()
    
    return render_template('ticket.html', ticket=ticket, user=user)

@app.route('/image/<int:ticket_id>')
def serve_image(ticket_id):
    conn = get_db_connection()
    ticket = conn.execute('SELECT image FROM tickets WHERE id = ?', (ticket_id,)).fetchone()
    conn.close()
    
    if ticket is None or ticket['image'] is None:
        return "Imagen de ticket no encontrada.", 404
        
    # Serve the blob bytes as an HTTP jpeg response
    return Response(ticket['image'], mimetype='image/jpeg')

if __name__ == '__main__':
    # Using Port 5001 to distinguish from Backend OCR (5000)
    app.run(host='0.0.0.0', port=5001, debug=True)
