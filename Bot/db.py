import os
import sqlite3
import datetime
import configparser

config = configparser.ConfigParser()
config.read(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config.ini"))
DB_NAME = os.path.expanduser(config.get("paths", "db_path", fallback="/app/runtime/scanshop.db"))

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_user_id INTEGER UNIQUE NOT NULL,
            username TEXT NULL,
            first_name TEXT NULL,
            last_name TEXT NULL
        )
    ''')
    
    # Create tickets table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            ocr_text TEXT NOT NULL,
            total_amount REAL NULL,
            currency TEXT NULL,
            ticket_date TEXT NULL,
            vendor TEXT NULL,
            image BLOB NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    ''')
    
    # Safe alteration for new schema (adding city and country)
    cursor.execute("PRAGMA table_info(tickets)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if 'country' not in columns:
        cursor.execute("ALTER TABLE tickets ADD COLUMN country TEXT NULL")
    if 'city' not in columns:
        cursor.execute("ALTER TABLE tickets ADD COLUMN city TEXT NULL")
    
    conn.commit()
    conn.close()

def save_user(telegram_user_id, username, first_name, last_name):
    """Inserts or updates a user in the DB. Returns the internal user_id."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT id FROM users WHERE telegram_user_id = ?", (telegram_user_id,))
    row = cursor.fetchone()
    
    if row:
        user_id = row[0]
        # Update user details just in case they changed
        cursor.execute('''
            UPDATE users SET username = ?, first_name = ?, last_name = ?
            WHERE id = ?
        ''', (username, first_name, last_name, user_id))
    else:
        cursor.execute('''
            INSERT INTO users (telegram_user_id, username, first_name, last_name)
            VALUES (?, ?, ?, ?)
        ''', (telegram_user_id, username, first_name, last_name))
        user_id = cursor.lastrowid
        
    conn.commit()
    conn.close()
    return user_id

def save_ticket(user_id, ocr_text, total_amount, currency, ticket_date, vendor, image_bytes, country=None, city=None):
    """Saves a finalized ticket to the database."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    now = datetime.datetime.now().isoformat()
    
    cursor.execute('''
        INSERT INTO tickets 
        (user_id, ocr_text, total_amount, currency, ticket_date, vendor, image, created_at, updated_at, country, city)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, ocr_text, total_amount, currency, ticket_date, vendor, image_bytes, now, now, country, city))
    
    conn.commit()
    conn.close()
