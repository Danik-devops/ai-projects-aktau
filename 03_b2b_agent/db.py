from contextlib import closing
from datetime import datetime, timezone
import sqlite3

import config


def connect():
    connection = sqlite3.connect(config.DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with closing(connect()) as connection, connection:
        connection.execute('''CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
            company_name TEXT NOT NULL, contact_name TEXT NOT NULL, phone TEXT NOT NULL,
            items_summary TEXT NOT NULL, total_kzt REAL NOT NULL,
            vat_included INTEGER NOT NULL, status TEXT NOT NULL)''')


def add_lead(company_name, contact_name, phone, items_summary, total_kzt, include_vat):
    with closing(connect()) as connection, connection:
        cursor = connection.execute('''INSERT INTO leads
            (created_at, company_name, contact_name, phone, items_summary, total_kzt, vat_included, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
            (datetime.now(timezone.utc).isoformat(), company_name, contact_name, phone,
             items_summary, total_kzt, int(include_vat), 'Новая'))
        return cursor.lastrowid


def recent_leads(limit=10):
    with closing(connect()) as connection:
        rows = connection.execute('SELECT * FROM leads ORDER BY id DESC LIMIT ?',
                                  (max(1, min(int(limit), 100)),)).fetchall()
        return [dict(row) for row in rows]
