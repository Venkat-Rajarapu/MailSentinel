"""SQLite database connection and initialization."""

import sqlite3

from config import Config
from backend.database.models import create_tables


def get_db_connection():
    """Create and return a SQLite database connection."""

    connection = sqlite3.connect(
        str(Config.DATABASE_PATH),
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    return connection


def initialize_database():
    """Initialize the application database."""

    Config.DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = get_db_connection()

    try:
        create_tables(connection)
        connection.commit()
    finally:
        connection.close()