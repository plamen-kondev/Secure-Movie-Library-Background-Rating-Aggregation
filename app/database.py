import pymysql
from pymysql.cursors import DictCursor
from app.config import get_settings
from pathlib import Path


def connect():
    s = get_settings()
    return pymysql.connect(
        host=s.db_host,
        port=s.db_port,
        user=s.db_user,
        password=s.db_password,
        database=s.db_name,
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=True,
        connect_timeout=5,
    )


def get_db():
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


SCHEMA_PATH = Path(__file__).resolve().parent.parent / "sql" / "schema.sql"


def init_db():
    text = SCHEMA_PATH.read_text(encoding="utf-8")
    statements = [s.strip() for s in text.split(";") if s.strip()]
    conn = connect()
    try:
        with conn.cursor() as cur:
            for statement in statements:
                cur.execute(statement)
    finally:
        conn.close()

