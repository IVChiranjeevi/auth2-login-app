import hmac
import secrets

from fastapi import HTTPException, Request


def ensure_csrf_token(request: Request):
    token = request.session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf_token"] = token
    return token


def require_csrf_token(request: Request, submitted_token):
    expected_token = request.session.get("csrf_token", "")
    if not expected_token or not submitted_token or not hmac.compare_digest(
        submitted_token, expected_token
    ):
        raise HTTPException(
            status_code=403,
            detail="Your session expired. Refresh and try again.",
        )
