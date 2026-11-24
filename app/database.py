"""One MySQL connection boundary shared by the team's services."""
from contextlib import contextmanager

import mysql.connector


class DatabaseError(RuntimeError):
    """Safe error for callers; never expose connection details in the UI."""

    def __init__(self, errno=None):
        super().__init__("The database operation could not be completed.")
        self.errno = errno


class Database:
    def __init__(self, config):
        for key in ("DB_USER", "DB_NAME"):
            if not config.get(key):
                raise ValueError(f"Set {key} in .env before using MySQL.")
        self.options = {
            "host": config.get("DB_HOST", "127.0.0.1"),
            "port": int(config.get("DB_PORT", 3306)),
            "user": config["DB_USER"],
            "password": config.get("DB_PASSWORD", ""),
            "database": config["DB_NAME"],
            "charset": "utf8mb4",
            "collation": "utf8mb4_unicode_ci",
            "time_zone": "+00:00",
            "sql_mode": "STRICT_TRANS_TABLES,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
            "autocommit": False,
            "connection_timeout": 5,
        }
        if config.get("DB_SSL_CA"):
            self.options.update(ssl_ca=config["DB_SSL_CA"],
                                ssl_verify_cert=True, ssl_verify_identity=True)

    @contextmanager
    def transaction(self):
        """A connection per transaction, closed on success and failure."""
        connection = None
        try:
            connection = mysql.connector.connect(**self.options)
            yield connection
            connection.commit()
        except mysql.connector.Error as exc:
            if connection is not None:
                connection.rollback()
            raise DatabaseError(exc.errno) from exc
        except Exception:
            if connection is not None:
                connection.rollback()
            raise
        finally:
            if connection is not None:
                connection.close()

    def fetch_all(self, sql, params=()):
        with self.transaction() as connection:
            with connection.cursor(dictionary=True, buffered=True) as cursor:
                cursor.execute(sql, params)
                return cursor.fetchall()

    def fetch_one(self, sql, params=()):
        with self.transaction() as connection:
            with connection.cursor(dictionary=True, buffered=True) as cursor:
                cursor.execute(sql, params)
                return cursor.fetchone()

    def execute(self, sql, params=()):
        with self.transaction() as connection:
            with connection.cursor() as cursor:
                cursor.execute(sql, params)
                return cursor.rowcount
