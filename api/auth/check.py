from fastapi import APIRouter, Request

from .csrf import ensure_csrf_token

router = APIRouter()


@router.get("/check")
def check(request: Request):
    return {
        "authenticated": bool(request.session.get("user_id")),
        "csrf_token": ensure_csrf_token(request),
        "google_sso_enabled": request.app.state.google_oauth is not None,
    }
