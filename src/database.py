import sqlite3
from pathlib import Path


def get_connection(db_path):
    """Return a fresh connection with rows accessible by column name."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database(db_path):
    """Create the games table if it does not exist."""
    connection = get_connection(db_path)
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS games (
                rank INTEGER,
                name TEXT,
                platform TEXT,
                year INTEGER,
                genre TEXT,
                publisher TEXT,
                na_sales REAL,
                eu_sales REAL,
                jp_sales REAL,
                other_sales REAL,
                global_sales REAL
            )
            """
        )
        connection.commit()
    finally:
        connection.close()
