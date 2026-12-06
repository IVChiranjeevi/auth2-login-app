from fastapi import APIRouter, HTTPException, Request

router = APIRouter()


@router.get("/userinfo")
def userinfo(request: Request):
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return {
        "user_id": user_id,
        "auth_provider": request.session.get("auth_provider", "local"),
    }
