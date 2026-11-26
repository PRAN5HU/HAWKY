"""SQLite persistence for prevention actions."""
import sqlite3
from config.settings import DB_DIR
import pandas as pd

DB_PATH=DB_DIR/"hawky.sqlite3"
def _connect(): return sqlite3.connect(DB_PATH)
def init_db():
    with _connect() as c:
        c.execute("CREATE TABLE IF NOT EXISTS cases (id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,owner TEXT NOT NULL,priority TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'Open',created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
def save_case(title,owner,priority):
    with _connect() as c:c.execute("INSERT INTO cases(title,owner,priority) VALUES (?,?,?)",(title,owner,priority))
def update_case(case_id,status):
    with _connect() as c:c.execute("UPDATE cases SET status=? WHERE id=?",(status,int(case_id)))
def list_cases():
    with _connect() as c:return pd.read_sql_query("SELECT * FROM cases ORDER BY created_at DESC,id DESC",c)
