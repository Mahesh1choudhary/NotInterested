import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from service.app_src.llm.classification_schemas import Confidence, PostCategory


class LabelSource(str, Enum):
    SERVICE = "service"          # classified by our own LLM stack
    CONTRIBUTION = "contribution"  # contributed by a user's extension


@dataclass
class StoredEntry:
    """One raw classification observation for a URN. Multiple entries per URN
    accumulate (different users / models)"""
    category: PostCategory
    confidence: Confidence
    model_name: str
    taxonomy_version: int
    classified_at: datetime
    source: LabelSource


@dataclass
class AggregatedLabel:
    """The label served for a URN after combining all stored entries."""
    category: PostCategory
    confidence: Confidence
    model_name: str
    taxonomy_version: int
    agreement_count: int  # how many entries voted for the winning category


class ClassificationStore(ABC):

    @abstractmethod
    def save_entry(self, urn: str, entry: StoredEntry) -> None:
        pass

    @abstractmethod
    def get_aggregated_label(self, urn: str, taxonomy_version: int) -> AggregatedLabel | None:
        pass


class InMemoryClassificationStore(ClassificationStore):
    """MVP store. will swap for a DB-backed implementation later — the
    aggregation here is simple majority vote; the weighted-consensus scheme
    (model tiers + reputation, see DESIGN_NOTES.md) replaces it in phase 3."""

    def __init__(self):
        self._entries: dict[str, list[StoredEntry]] = {}
        self._lock = threading.Lock()

    def save_entry(self, urn: str, entry: StoredEntry) -> None:
        with self._lock:
            self._entries.setdefault(urn, []).append(entry)

    def get_aggregated_label(self, urn: str, taxonomy_version: int) -> AggregatedLabel | None:
        with self._lock:
            entries = [e for e in self._entries.get(urn, []) if e.taxonomy_version == taxonomy_version]

        if not entries:
            return None

        votes: dict[PostCategory, list[StoredEntry]] = {}
        for entry in entries:
            votes.setdefault(entry.category, []).append(entry)

        winning_category = max(votes, key=lambda category: len(votes[category]))
        winners = votes[winning_category]
        best = max(winners, key=lambda e: e.classified_at)  # most recent among winners

        return AggregatedLabel(
            category=winning_category,
            confidence=best.confidence,
            model_name=best.model_name,
            taxonomy_version=taxonomy_version,
            agreement_count=len(winners),
        )