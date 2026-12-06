from fastapi import APIRouter

from .check import router as check_router
from .login import router as login_router
from .logout import router as logout_router
from .register import router as register_router
from .sso.google.callback import router as google_callback_router
from .sso.google.login import router as google_login_router
from .userinfo import router as userinfo_router

router = APIRouter(prefix="/api/auth", tags=["auth"])
router.include_router(login_router)
router.include_router(register_router)
router.include_router(logout_router)
router.include_router(check_router)
router.include_router(userinfo_router)
router.include_router(google_login_router)
router.include_router(google_callback_router)
