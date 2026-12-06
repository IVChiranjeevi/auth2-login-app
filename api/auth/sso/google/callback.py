from authlib.integrations.base_client.errors import OAuthError
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from ...database import link_google_identity

router = APIRouter()


@router.get("/sso/google/callback", name="google_callback")
async def google_callback(request: Request):
    google = request.app.state.google_oauth
    if google is None:
        raise HTTPException(status_code=503, detail="Google SSO is not configured.")

    try:
        token = await google.authorize_access_token(request)
    except OAuthError as error:
        raise HTTPException(
            status_code=400, detail="Google sign-in could not be completed."
        ) from error

    profile = token.get("userinfo")
    if not profile:
        raise HTTPException(status_code=403, detail="Google did not return user info.")

    subject = profile.get("sub")
    email = profile.get("email", "").strip().lower()
    if not subject or not email or profile.get("email_verified") is not True:
        raise HTTPException(
            status_code=403, detail="A verified Google email is required."
        )

    user_id = link_google_identity(
        request.app.state.database_path,
        subject,
        email,
    )
    if not user_id:
        raise HTTPException(
            status_code=403,
            detail=(
                "Create a local account with this verified Google email "
                "before using Google sign-in."
            ),
        )

    request.session.clear()
    request.session["user_id"] = user_id
    request.session["auth_provider"] = "google"
    return RedirectResponse(request.app.state.frontend_url, status_code=303)
