import pymysql
from pymysql.cursors import DictCursor
from app.config import get_settings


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