from fastapi import APIRouter, HTTPException, Request

router = APIRouter()


@router.get("/sso/google/login", name="google_login")
async def google_login(request: Request):
    google = request.app.state.google_oauth
    if google is None:
        raise HTTPException(status_code=503, detail="Google SSO is not configured.")

    redirect_uri = request.app.state.google_redirect_uri or str(
        request.url_for("google_callback")
    )
    return await google.authorize_redirect(request, redirect_uri)
