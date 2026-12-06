from fastapi import APIRouter, Header, Request

from .csrf import require_csrf_token

router = APIRouter()


@router.post("/logout")
def logout(
    request: Request,
    x_csrf_token: str | None = Header(default=None),
):
    require_csrf_token(request, x_csrf_token)
    request.session.clear()
    return {"authenticated": False}
