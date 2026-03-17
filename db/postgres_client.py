import os
from contextlib import contextmanager

from dotenv import load_dotenv

import psycopg2
from psycopg2.extras import RealDictCursor


def _get_pg_config():
    load_dotenv()
    return {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "5432")),
        "user": os.getenv("DB_USER", "postgres"),
        "password": os.getenv("DB_PASSWORD", ""),
        "dbname": os.getenv("DB_NAME", "module33_db"),
    }


@contextmanager
def pg_conn():
    cfg = _get_pg_config()
    conn = psycopg2.connect(**cfg)
    try:
        yield conn
    finally:
        conn.close()


def pg_query(sql: str, params=None):
    """
    Execute a read-only query and return a list[dict].
    """
    with pg_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            return cur.fetchall()


def pg_execute(sql: str, params=None):
    """
    Execute a write statement and commit.
    """
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
        conn.commit()

