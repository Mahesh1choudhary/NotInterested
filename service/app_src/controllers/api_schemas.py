from pydantic import BaseModel, Field

from service.app_src.llm.classification_schemas import Confidence, PostCategory, PostInput
from service.app_src.storage.classification_store import LabelSource

MAX_POSTS_PER_REQUEST = 50
MAX_URNS_PER_LOOKUP = 200
MAX_CONTRIBUTIONS_PER_REQUEST = 200

class ClassifyPostsRequest(BaseModel):
    posts: list[PostInput] = Field(min_length=1, max_length=MAX_POSTS_PER_REQUEST)


class ClassifiedPost(BaseModel):
    urn: str
    category: PostCategory
    confidence: Confidence
    model_name: str # llm model used for classification
    source: LabelSource


class ClassifyPostsResponse(BaseModel):
    taxonomy_version: int
    results: list[ClassifiedPost]


class LookupRequest(BaseModel):
    urns: list[str] = Field(min_length=1, max_length=MAX_URNS_PER_LOOKUP)


class LookupResponse(BaseModel):
    taxonomy_version: int
    labels: dict[str, ClassifiedPost]


class ContributedClassification(BaseModel):
    """A label produced client-side (user's own LLM or local model)."""
    urn: str
    category: PostCategory
    confidence: Confidence
    model_name: str
    taxonomy_version: int


class ContributeRequest(BaseModel):
    contributions: list[ContributedClassification] = Field(min_length=1, max_length=MAX_CONTRIBUTIONS_PER_REQUEST)


class ContributeResponse(BaseModel):
    accepted: int
    rejected_wrong_taxonomy: int