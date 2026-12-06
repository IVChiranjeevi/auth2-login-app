import os
import sqlite3
from contextlib import closing

from werkzeug.security import check_password_hash, generate_password_hash


def initialize_database(database_path):
    os.makedirs(os.path.dirname(os.path.abspath(database_path)), exist_ok=True)
    with closing(sqlite3.connect(database_path)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL COLLATE NOCASE UNIQUE,
                password_hash TEXT NOT NULL
            )
            """
        )
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS oauth_identities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                provider TEXT NOT NULL,
                subject TEXT NOT NULL,
                user_id TEXT NOT NULL COLLATE NOCASE,
                UNIQUE(provider, subject),
                UNIQUE(provider, user_id),
                FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
            )
            """
        )
        db.commit()


def connect_database(database_path):
    db = sqlite3.connect(database_path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def authenticate_user(database_path, user_id, password):
    with closing(connect_database(database_path)) as db:
        user = db.execute(
            "SELECT user_id, password_hash FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    if user and check_password_hash(user["password_hash"], password):
        return user["user_id"]
    return None


def create_local_user(database_path, user_id, password):
    with closing(connect_database(database_path)) as db:
        db.execute(
            "INSERT INTO users (user_id, password_hash) VALUES (?, ?)",
            (user_id, generate_password_hash(password)),
        )
        db.commit()


def link_google_identity(database_path, subject, email):
    with closing(connect_database(database_path)) as db:
        identity = db.execute(
            """
            SELECT user_id FROM oauth_identities
            WHERE provider = ? AND subject = ?
            """,
            ("google", subject),
        ).fetchone()
        if identity:
            return identity["user_id"]

        user = db.execute(
            "SELECT user_id FROM users WHERE user_id = ?",
            (email,),
        ).fetchone()
        if not user:
            return None

        db.execute(
            """
            INSERT INTO oauth_identities (provider, subject, user_id)
            VALUES (?, ?, ?)
            """,
            ("google", subject, user["user_id"]),
        )
        db.commit()
        return user["user_id"]
