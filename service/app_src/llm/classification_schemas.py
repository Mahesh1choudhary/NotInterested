from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

# Bump whenever categories or their definitions change. Labels produced under
# different versions are not mergeable (see DESIGN_NOTES.md).
TAXONOMY_VERSION = 1


class PostCategory(str, Enum):
    JOB_OPENING = "job_opening"                # hiring announcements, "we are looking for..."
    REFERRAL = "referral"                      # offering or asking for referrals
    PERSONAL_MILESTONE = "personal_milestone"  # new job, promotion, work anniversary, graduation
    COMPANY_PROMOTION = "company_promotion"    # product launches, company marketing, press
    THOUGHT_LEADERSHIP = "thought_leadership"  # opinions, advice, industry insights
    EDUCATIONAL = "educational"                # tutorials, courses, learning resources
    EVENT = "event"                            # webinars, conferences, meetups
    MEME_HUMOR = "meme_humor"
    POLL = "poll"
    OTHER = "other"


class AuthorType(str, Enum):
    PERSON = "person"
    COMPANY = "company"
    UNKNOWN = "unknown"


class Confidence(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


# ---------------------------------------------------------------------------
# Input side — what goes TO the LLM
# ---------------------------------------------------------------------------

class PostInput(BaseModel):
    """One LinkedIn post to classify. `urn` is never sent to the LLM — posts
    are referenced by their index within the batch."""
    urn: str
    text: str
    author_type: AuthorType = AuthorType.UNKNOWN


class ClassificationRequest(BaseModel):
    """A batch of posts to classify in a single LLM call."""
    taxonomy_version: int = TAXONOMY_VERSION
    posts: list[PostInput]


# ---------------------------------------------------------------------------
# Output side — what comes FROM the LLM (instructor response_model)
# ---------------------------------------------------------------------------

class PostClassification(BaseModel):
    """Classification of one post. `post_index` refers to the position of the
    post in the request batch — cheaper and more reliable than having the
    model echo back long URNs."""
    post_index: int = Field(description="0-based index of the post in the input batch")
    category: PostCategory
    confidence: Confidence


class BatchClassificationResult(BaseModel):
    """The LLM's structured output for one batch. Must contain exactly one
    entry per input post."""
    classifications: list[PostClassification]


# ---------------------------------------------------------------------------
# Service-side envelope — what gets stored / contributed (NOT LLM output)
# ---------------------------------------------------------------------------

class ClassificationRecord(BaseModel):
    """A finished classification as the service stores it and as extensions
    contribute it: URN + label + which model produced it. Never contains
    post content."""
    urn: str
    category: PostCategory
    confidence: Confidence
    model_name: str
    taxonomy_version: int
    classified_at: datetime