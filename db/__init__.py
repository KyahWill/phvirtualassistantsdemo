import os

from .base import Database


def get_database() -> Database:
    backend = os.getenv("DB_BACKEND", "sqlite").lower()
    if backend == "sqlite":
        from .sqlite_adapter import SQLiteDatabase
        db_path = os.getenv("SQLITE_PATH", "phva.db")
        return SQLiteDatabase(db_path)
    if backend == "firestore":
        from .firestore_adapter import FirestoreDatabase
        return FirestoreDatabase()
    raise ValueError(f"Unknown DB_BACKEND: {backend!r}. Use 'sqlite' or 'firestore'.")
