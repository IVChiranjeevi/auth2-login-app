import os
import secrets
from pathlib import Path

from authlib.integrations.starlette_client import OAuth
from dotenv import load_dotenv
from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from api.auth.api_server import router as auth_router
from api.auth.database import initialize_database

load_dotenv()


def create_app(
    database_path=None,
    secret_key=None,
    google_client_id=None,
    google_client_secret=None,
    google_redirect_uri=None,
    cookie_secure=None,
):
    app = FastAPI(title="Auth BFF", version="1.0.0")
    app.state.database_path = database_path or os.environ.get(
        "DATABASE_PATH", str(Path("instance") / "users.sqlite3")
    )
    initialize_database(app.state.database_path)

    client_id = (
        google_client_id
        if google_client_id is not None
        else os.environ.get("GOOGLE_CLIENT_ID")
    )
    client_secret = (
        google_client_secret
        if google_client_secret is not None
        else os.environ.get("GOOGLE_CLIENT_SECRET")
    )
    app.state.google_redirect_uri = (
        google_redirect_uri
        if google_redirect_uri is not None
        else os.environ.get("GOOGLE_REDIRECT_URI")
    )
    app.state.frontend_url = os.environ.get(
        "FRONTEND_URL", "http://localhost:5173/"
    )
    app.state.google_oauth = None

    if client_id and client_secret:
        oauth = OAuth()
        oauth.register(
            name="google",
            client_id=client_id,
            client_secret=client_secret,
            server_metadata_url=(
                "https://accounts.google.com/.well-known/openid-configuration"
            ),
            client_kwargs={"scope": "openid email profile"},
        )
        app.state.google_oauth = oauth.create_client("google")

    app.add_middleware(
        SessionMiddleware,
        secret_key=secret_key or os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        session_cookie="auth_session",
        same_site="lax",
        https_only=(
            cookie_secure
            if cookie_secure is not None
            else os.environ.get("COOKIE_SECURE", "").lower() == "true"
        ),
    )
    app.include_router(auth_router)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app


app = create_app()
