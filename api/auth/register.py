import sqlite3

from fastapi import APIRouter, Header, HTTPException, Request

from .csrf import require_csrf_token
from .database import create_local_user
from .schemas import Credentials

router = APIRouter()


@router.post("/register", status_code=201)
def register(
    credentials: Credentials,
    request: Request,
    x_csrf_token: str | None = Header(default=None),
):
    require_csrf_token(request, x_csrf_token)
    user_id = credentials.user_id.strip().lower()
    password = credentials.password
    if not 3 <= len(user_id) <= 64 or any(char.isspace() for char in user_id):
        raise HTTPException(
            status_code=400,
            detail="User ID must be 3–64 characters with no spaces.",
        )
    if not 8 <= len(password) <= 128:
        raise HTTPException(
            status_code=400,
            detail="Password must be between 8 and 128 characters.",
        )

    try:
        create_local_user(request.app.state.database_path, user_id, password)
    except sqlite3.IntegrityError as error:
        raise HTTPException(
            status_code=409, detail="That User ID is already registered."
        ) from error

    request.session.clear()
    request.session["user_id"] = user_id
    request.session["auth_provider"] = "local"
    return {"authenticated": True, "user_id": user_id}
