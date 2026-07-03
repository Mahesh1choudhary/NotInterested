from service.app_src.commons.service_logger import setup_logger
from service.app_src.commons.utils import current_time_in_utc
from service.app_src.llm.classification_schemas import (
    BatchClassificationResult,
    ClassificationRecord,
    ClassificationRequest,
)
from service.app_src.llm.free_tier_llms.llm_router import LLMRouter, RoutedLLMResponse
from service.app_src.llm.llm_prompts import build_classification_messages

logger = setup_logger()


class PostClassifier:

    def __init__(self, router: LLMRouter):
        self._router = router

    async def classify(self, request: ClassificationRequest) -> list[ClassificationRecord]:

        messages = build_classification_messages(request)
        routed: RoutedLLMResponse = await self._router.call(
            response_model=BatchClassificationResult,
            messages=messages,
            agent_name="post_classifier",
            method_name="classify",
        )
        result: BatchClassificationResult = routed.parsed

        classified_at = current_time_in_utc()
        records: list[ClassificationRecord] = []
        seen_indexes: set[int] = set()

        for classification in result.classifications:
            index = classification.post_index
            if index < 0 or index >= len(request.posts):
                logger.warning(f"LLM returned out-of-range post_index {index}; skipping")
                continue
            if index in seen_indexes:
                logger.warning(f"LLM returned duplicate post_index {index}; keeping first")
                continue
            seen_indexes.add(index)

            records.append(ClassificationRecord(
                urn=request.posts[index].urn,
                category=classification.category,
                confidence=classification.confidence,
                model_name=routed.model_name,
                taxonomy_version=request.taxonomy_version,
                classified_at=classified_at,
            ))

        missing = set(range(len(request.posts))) - seen_indexes
        if missing:
            logger.warning(f"LLM returned no classification for post indexes {sorted(missing)}")

        return records