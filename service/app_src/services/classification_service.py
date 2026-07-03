from service.app_src.commons.service_logger import setup_logger
from service.app_src.llm.classification_schemas import (
    TAXONOMY_VERSION,
    ClassificationRecord,
    ClassificationRequest,
    PostInput,
)
from service.app_src.llm.post_classifier import PostClassifier
from service.app_src.storage.classification_store import (
    AggregatedLabel,
    ClassificationStore,
    LabelSource,
    StoredEntry,
)

logger = setup_logger()


class ClassificationService:
    """Business logic for classification: cache-first classify, label lookup,
    and accepting contributed labels. Controllers stay thin and call this."""

    def __init__(self, post_classifier: PostClassifier, classification_store: ClassificationStore):
        self._post_classifier = post_classifier
        self._classification_store = classification_store

    async def classify_posts(self, posts: list[PostInput]) -> dict[str, AggregatedLabel]:
        """Cache-first: URNs with a stored label are served without an LLM
        call; only misses go through the classifier and are saved back."""
        labels: dict[str, AggregatedLabel] = {}
        misses: list[PostInput] = []

        for post in posts:
            if post.urn in labels:  # duplicate URN within the request
                continue
            cached = self._classification_store.get_aggregated_label(post.urn, TAXONOMY_VERSION)
            if cached is not None:
                labels[post.urn] = cached
            else:
                misses.append(post)

        if misses:
            records = await self._post_classifier.classify(ClassificationRequest(posts=misses))
            for record in records:
                self._save_record(record, LabelSource.SERVICE)
                labels[record.urn] = AggregatedLabel(
                    category=record.category,
                    confidence=record.confidence,
                    model_name=record.model_name,
                    taxonomy_version=record.taxonomy_version,
                    agreement_count=1,
                )

        return labels

    def lookup_labels(self, urns: list[str]) -> dict[str, AggregatedLabel]:
        labels: dict[str, AggregatedLabel] = {}
        for urn in urns:
            cached = self._classification_store.get_aggregated_label(urn, TAXONOMY_VERSION)
            if cached is not None:
                labels[urn] = cached
        return labels

    def accept_contributions(self, records: list[ClassificationRecord]) -> tuple[int, int]:
        """Store contributed labels. Records under an old taxonomy version are
        rejected — labels are not mergeable across versions. Returns
        (accepted, rejected_wrong_taxonomy).

        TODO (phase 3, see DESIGN_NOTES.md): per-client rate limiting and
        reputation before contributions influence served labels at scale."""
        accepted = 0
        rejected_wrong_taxonomy = 0

        for record in records:
            if record.taxonomy_version != TAXONOMY_VERSION:
                rejected_wrong_taxonomy += 1
                continue
            self._save_record(record, LabelSource.CONTRIBUTION)
            accepted += 1

        if rejected_wrong_taxonomy:
            logger.warning(f"Rejected {rejected_wrong_taxonomy} contributions with stale taxonomy version")

        return accepted, rejected_wrong_taxonomy

    def _save_record(self, record: ClassificationRecord, source: LabelSource) -> None:
        self._classification_store.save_entry(record.urn, StoredEntry(
            category=record.category,
            confidence=record.confidence,
            model_name=record.model_name,
            taxonomy_version=record.taxonomy_version,
            classified_at=record.classified_at,
            source=source,
        ))