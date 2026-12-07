import logging
import sqlite3

import pandas as pd

from .database import get_connection, initialize_database

logger = logging.getLogger(__name__)
GAME_COLUMNS = [
    "rank", "name", "platform", "year", "genre", "publisher",
    "na_sales", "eu_sales", "jp_sales", "other_sales", "global_sales",
]


class GameStorage:
    def __init__(self, db_path="data/games.db"):
        self.db_path = db_path
        initialize_database(self.db_path)

    def save(self, df):
        """Replace all game rows in one transaction."""
        df = df.astype(object).where(df.notna(), None)
        rows = df[GAME_COLUMNS].values.tolist()
        placeholders = ", ".join("?" for _ in GAME_COLUMNS)
        connection = get_connection(self.db_path)
        try:
            connection.execute("DELETE FROM games")
            connection.executemany(
                f"INSERT INTO games ({', '.join(GAME_COLUMNS)}) VALUES ({placeholders})",
                rows,
            )
            connection.commit()
            logger.debug(f"Stored games in SQLite: rows={len(rows)}")
        except sqlite3.Error:
            connection.rollback()
            raise
        finally:
            connection.close()

    def get(self):
        """Return every stored game as a DataFrame, ordered by rank."""
        return self.get_filtered()

    def get_filtered(self, genre=None, platform=None, publisher=None, start_year=None, end_year=None):
        """Return games matching every filter that is not None, ordered by rank."""
        conditions, params = [], []
        for column, value in [("genre", genre), ("platform", platform), ("publisher", publisher)]:
            if value is not None:
                conditions.append(f"{column} = ?")
                params.append(value)
        if start_year is not None:
            conditions.append("year >= ?")
            params.append(start_year)
        if end_year is not None:
            conditions.append("year <= ?")
            params.append(end_year)

        sql = f"SELECT {', '.join(GAME_COLUMNS)} FROM games"
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY rank"

        connection = get_connection(self.db_path)
        try:
            df = pd.read_sql_query(sql, connection, params=params)
            logger.debug(f"Filtered games: conditions={conditions}, params={params}, rows={len(df)}")
            return df
        finally:
            connection.close()

    def get_meta(self):
        """Return the distinct genres, platforms, publishers, and the year range."""
        connection = get_connection(self.db_path)
        try:
            meta = {}
            for column in ["genre", "platform", "publisher"]:
                rows = connection.execute(f"SELECT DISTINCT {column} FROM games ORDER BY {column}").fetchall()
                meta[f"{column}s"] = [row[0] for row in rows]
            meta["min_year"], meta["max_year"] = connection.execute("SELECT MIN(year), MAX(year) FROM games").fetchone()
            return meta
        finally:
            connection.close()
