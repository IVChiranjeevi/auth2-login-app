from fastapi import APIRouter, Header, HTTPException, Request

from .csrf import require_csrf_token
from .database import authenticate_user
from .schemas import Credentials

router = APIRouter()


@router.post("/login")
def login(
    credentials: Credentials,
    request: Request,
    x_csrf_token: str | None = Header(default=None),
):
    require_csrf_token(request, x_csrf_token)
    user_id = credentials.user_id.strip().lower()
    if not user_id or len(user_id) > 64 or len(credentials.password) > 128:
        raise HTTPException(status_code=400, detail="User ID or password is invalid.")

    authenticated_user = authenticate_user(
        request.app.state.database_path, user_id, credentials.password
    )
    if not authenticated_user:
        raise HTTPException(
            status_code=401, detail="User ID or password is incorrect."
        )

    request.session.clear()
    request.session["user_id"] = authenticated_user
    request.session["auth_provider"] = "local"
    return {"authenticated": True, "user_id": authenticated_user}
