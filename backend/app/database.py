import pyodbc
from app.config import settings
from typing import Generator

_connection_string = (
    f"Driver={{ODBC Driver 17 for SQL Server}};"
    f"Server={settings.DB_SERVER};"
    f"Database={settings.DB_NAME};"
    f"Trusted_Connection={settings.DB_TRUSTED};"
)

# Fallback with SQL Auth
_connection_string_auth = (
    f"Driver={{ODBC Driver 17 for SQL Server}};"
    f"Server={settings.DB_SERVER};"
    f"Database={settings.DB_NAME};"
    f"UID={settings.DB_USER};"
    f"PWD={settings.DB_PASSWORD};"
)


def get_connection():
    """Get a raw pyodbc connection. Tries Windows Auth first, then SQL Auth."""
    try:
        if settings.DB_TRUSTED.lower() == "yes":
            return pyodbc.connect(_connection_string)
        else:
            return pyodbc.connect(_connection_string_auth)
    except Exception:
        return pyodbc.connect(_connection_string_auth)


def get_db() -> Generator:
    """FastAPI dependency — yields a connection and closes it after the request."""
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()


def rows_to_dicts(cursor) -> list[dict]:
    """Convert cursor rows to list of dicts."""
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]
