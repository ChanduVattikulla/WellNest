from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.features import require_feature
from app.database.session import get_db
from app.models.user import User
from app.schemas.wellness import InsightsSummaryResponse
from app.services import insights_service

try:
    from app.core.dependencies import get_current_user
except ImportError:  # pragma: no cover - wired when Phase 3 auth lands

    def get_current_user() -> User:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication dependency not wired.",
        )


router = APIRouter(
    prefix="/insights",
    tags=["insights"],
    dependencies=[Depends(require_feature("rule_based_insights"))],
)


@router.get("/summary", response_model=InsightsSummaryResponse)
def get_insights_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InsightsSummaryResponse:
    """Return factual rule-based weekly observations derived strictly from stored records."""
    return insights_service.get_weekly_insights_summary(db, current_user)
