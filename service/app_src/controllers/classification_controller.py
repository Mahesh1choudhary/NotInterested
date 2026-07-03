from fastapi import APIRouter, Depends, HTTPException

from service.app_src.commons.service_logger import setup_logger
from service.app_src.commons.utils import current_time_in_utc
from service.app_src.controllers.api_schemas import (
    ClassifiedPost,
    ClassifyPostsRequest,
    ClassifyPostsResponse,
    ContributeRequest,
    ContributeResponse,
    LookupRequest,
    LookupResponse,
)
from service.app_src.controllers.dependency.dependency_functions import get_classification_service
from service.app_src.llm.classification_schemas import TAXONOMY_VERSION, ClassificationRecord
from service.app_src.services.classification_service import ClassificationService
from service.app_src.storage.classification_store import AggregatedLabel, LabelSource

router = APIRouter(prefix="/v1/classifications", tags=["classifications"])
logger = setup_logger()


def _to_classified_post(urn: str, label: AggregatedLabel) -> ClassifiedPost:
    return ClassifiedPost(
        urn=urn,
        category=label.category,
        confidence=label.confidence,
        model_name=label.model_name,
        source=LabelSource.SERVICE,
    )


@router.post("/classify", response_model=ClassifyPostsResponse)
async def classify_posts(
    body: ClassifyPostsRequest,
    classification_service: ClassificationService = Depends(get_classification_service)
) -> ClassifyPostsResponse:
    """Send posts (urn + text), get a label per post."""
    try:
        labels = await classification_service.classify_posts(body.posts)
        return ClassifyPostsResponse(
            taxonomy_version=TAXONOMY_VERSION,
            results=[_to_classified_post(urn, label) for urn, label in labels.items()],
        )
    except Exception:
        logger.error("Error classifying posts", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.post("/lookup", response_model=LookupResponse)
async def lookup_labels(
    body: LookupRequest,
    classification_service: ClassificationService = Depends(get_classification_service)
) -> LookupResponse:
    """Batch label lookup by URN only — no post content ever sent."""
    try:
        labels = classification_service.lookup_labels(body.urns)
        return LookupResponse(
            taxonomy_version=TAXONOMY_VERSION,
            labels={urn: _to_classified_post(urn, label) for urn, label in labels.items()},
        )
    except Exception:
        logger.error("Error looking up labels", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.post("/contribute", response_model=ContributeResponse)
async def contribute_classifications(
    body: ContributeRequest,
    classification_service: ClassificationService = Depends(get_classification_service)
) -> ContributeResponse:
    """Accept labels produced client-side. Labels only — no post content."""
    try:
        received_at = current_time_in_utc()  # server-stamped; client timestamps are not trusted
        records = [
            ClassificationRecord(
                urn=contribution.urn,
                category=contribution.category,
                confidence=contribution.confidence,
                model_name=contribution.model_name,
                taxonomy_version=contribution.taxonomy_version,
                classified_at=received_at,
            )
            for contribution in body.contributions
        ]

        accepted, rejected_wrong_taxonomy = classification_service.accept_contributions(records)
        return ContributeResponse(accepted=accepted, rejected_wrong_taxonomy=rejected_wrong_taxonomy)
    except Exception:
        logger.error("Error accepting contributions", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")