from fastapi import APIRouter

from app.api.v1.routes.features import router as features_router

api_router = APIRouter()
api_router.include_router(features_router)
