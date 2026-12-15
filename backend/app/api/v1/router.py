from fastapi import APIRouter

from app.api.v1.routes.auth import router as auth_router
from app.api.v1.routes.dashboard import router as dashboard_router
from app.api.v1.routes.exercises import router as exercises_router
from app.api.v1.routes.features import router as features_router
from app.api.v1.routes.habits import router as habits_router
from app.api.v1.routes.insights import router as insights_router
from app.api.v1.routes.journals import router as journals_router
from app.api.v1.routes.moods import router as moods_router
from app.api.v1.routes.progress import router as progress_router
from app.api.v1.routes.users import router as users_router

api_router = APIRouter()
api_router.include_router(features_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(dashboard_router)
api_router.include_router(moods_router)
api_router.include_router(journals_router)
api_router.include_router(habits_router)
api_router.include_router(exercises_router)
api_router.include_router(progress_router)
api_router.include_router(insights_router)
