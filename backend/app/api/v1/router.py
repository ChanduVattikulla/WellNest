from fastapi import APIRouter

from app.api.v1.routes.auth import router as auth_router
from app.api.v1.routes.features import router as features_router
from app.api.v1.routes.users import router as users_router

api_router = APIRouter()
api_router.include_router(features_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
