from service.app_src.llm.classification_schemas import ClassificationRequest, PostCategory

# Definitions the LLM classifies against. Keep in sync with PostCategory —
# changing meanings here requires bumping TAXONOMY_VERSION.
_CATEGORY_DEFINITIONS: dict[PostCategory, str] = {
    PostCategory.JOB_OPENING: "Hiring announcements: 'we are hiring', open roles, links to job applications.",
    PostCategory.REFERRAL: "Offering to refer candidates, or asking for a referral to a company.",
    PostCategory.PERSONAL_MILESTONE: "New job, promotion, work anniversary, graduation, certification, personal achievement.",
    PostCategory.COMPANY_PROMOTION: "Product launches, company marketing, press releases, feature announcements.",
    PostCategory.THOUGHT_LEADERSHIP: "Opinions, career advice, industry insights, lessons learned, hot takes.",
    PostCategory.EDUCATIONAL: "Tutorials, how-tos, courses, learning resources, technical explanations.",
    PostCategory.EVENT: "Webinars, conferences, meetups, hackathons — announcements or recaps.",
    PostCategory.MEME_HUMOR: "Jokes, memes, satire, engagement-bait humor.",
    PostCategory.POLL: "Posts whose primary content is a poll / asking readers to vote.",
    PostCategory.OTHER: "Anything that does not clearly fit one of the categories above.",
}


def _build_taxonomy_block() -> str:
    return "\n".join(f"- {category.value}: {definition}" for category, definition in _CATEGORY_DEFINITIONS.items())


CLASSIFICATION_SYSTEM_PROMPT = f"""You classify LinkedIn feed posts into exactly one category each.

Categories:
{_build_taxonomy_block()}

Rules:
- Return exactly one classification per input post, using the post's 0-based index as post_index.
- Pick the single best-fitting category. If a post fits multiple, choose the one describing its PRIMARY intent (e.g. a job opening announced with humor is still job_opening).
- Use confidence "high" only when the category is unambiguous, "medium" when reasonably clear, "low" when guessing.
- If nothing fits clearly, use category "other" with confidence "low".
- Posts may be in any language; classify by meaning, not language."""


def build_classification_messages(request: ClassificationRequest) -> list:
    post_lines = []
    for index, post in enumerate(request.posts):
        post_lines.append(f"[{index}] (author: {post.author_type.value})\n{post.text}")

    user_content = "Classify the following posts:\n\n" + "\n\n---\n\n".join(post_lines)

    return [
        {"role": "system", "content": CLASSIFICATION_SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]