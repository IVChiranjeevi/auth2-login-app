import hmac
import os
import secrets
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        DATABASE=os.environ.get(
            "DATABASE_PATH", str(Path(app.instance_path) / "users.sqlite3")
        ),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "").lower() == "true",
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)

    def connect_db():
        db = sqlite3.connect(app.config["DATABASE"])
        db.row_factory = sqlite3.Row
        return db

    @contextmanager
    def database():
        db = connect_db()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def initialize_db():
        database_path = app.config["DATABASE"]
        os.makedirs(os.path.dirname(os.path.abspath(database_path)), exist_ok=True)
        with database() as db:
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    password_hash TEXT NOT NULL
                )
                """
            )

    initialize_db()

    def new_csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        return session["csrf_token"]

    def csrf_is_valid():
        submitted = request.form.get("csrf_token", "")
        expected = session.get("csrf_token", "")
        return bool(expected) and hmac.compare_digest(submitted, expected)

    def authenticate(user_id, password):
        with database() as db:
            user = db.execute(
                "SELECT user_id, password_hash FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            return user["user_id"]
        return None

    @app.get("/")
    def login_page():
        csrf_token = new_csrf_token()
        return render_template(
            "index.html",
            csrf_token=csrf_token,
            signed_in_user=session.get("user_id"),
        )

    @app.post("/")
    def submit_login_page():
        if not csrf_is_valid():
            flash("Your session expired. Please try again.", "error")
            return redirect(url_for("login_page"))

        action = request.form.get("action", "")
        user_id = request.form.get("user_id", "").strip().lower()
        password = request.form.get("password", "")

        if action == "register":
            if not 3 <= len(user_id) <= 64 or any(char.isspace() for char in user_id):
                flash("User ID must be 3–64 characters with no spaces.", "error")
                return redirect(url_for("login_page"))
            if not 8 <= len(password) <= 128:
                flash("Password must be between 8 and 128 characters.", "error")
                return redirect(url_for("login_page"))

            try:
                with database() as db:
                    db.execute(
                        "INSERT INTO users (user_id, password_hash) VALUES (?, ?)",
                        (user_id, generate_password_hash(password)),
                    )
            except sqlite3.IntegrityError:
                flash("That User ID is already registered.", "error")
                return redirect(url_for("login_page"))

            session.clear()
            session["user_id"] = user_id
            flash("Account created. You are now signed in.", "success")
            return redirect(url_for("login_page"))

        if action == "login":
            authenticated_user = authenticate(user_id, password)
            if authenticated_user:
                session.clear()
                session["user_id"] = authenticated_user
                flash("You are signed in.", "success")
            else:
                flash("User ID or password is incorrect.", "error")
            return redirect(url_for("login_page"))

        flash("Choose sign in or create account.", "error")
        return redirect(url_for("login_page"))

    @app.post("/logout")
    def logout():
        if not csrf_is_valid():
            flash("Your session expired. Please try again.", "error")
            return redirect(url_for("login_page"))
        session.clear()
        flash("You have been signed out.", "success")
        return redirect(url_for("login_page"))

    return app


app = create_app()


if __name__ == "__main__":
    app.run()
