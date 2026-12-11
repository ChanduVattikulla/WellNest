from fastapi import APIRouter
from pydantic import BaseModel

from app.core.features import FEATURE_REGISTRY, FeatureState

router = APIRouter(prefix="/features", tags=["features"])


class FeatureItemSchema(BaseModel):
    key: str
    name: str
    description: str
    section: str
    state: FeatureState
    enabled: bool


class FeatureCatalogResponse(BaseModel):
    features: list[FeatureItemSchema]


@router.get("", response_model=FeatureCatalogResponse)
def list_features() -> FeatureCatalogResponse:
    """Return centralized feature availability states for Version 1."""
    return FeatureCatalogResponse(
        features=[
            FeatureItemSchema(
                key=f.key,
                name=f.name,
                description=f.description,
                section=f.section,
                state=f.state,
                enabled=f.enabled,
            )
            for f in FEATURE_REGISTRY
        ]
    )
