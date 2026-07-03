from service.app_src.llm.free_tier_llms.free_tier_llm_provider_clients.cerebras_llm_provider import create_cerebras_provider
from service.app_src.llm.free_tier_llms.free_tier_llm_provider_clients.gemini_llm_provider import create_gemini_provider
from service.app_src.llm.free_tier_llms.free_tier_llm_provider_clients.groq_llm_provider import create_groq_provider
from service.app_src.llm.free_tier_llms.llm_router import LLMRouter
from service.app_src.llm.llm_manager import LLMManager
from service.app_src.llm.llm_model.gpt4o_mini_llm_model import GPT4OMiniLLMModel
from service.app_src.llm.post_classifier import PostClassifier


def initialize_llm_stack() -> PostClassifier:
    """Wire providers -> router -> manager. Call once at service startup
    (per thread, since LLMManager is thread-local)."""
    router = LLMRouter(
        llm_providers=[
            create_groq_provider(),      # cheapest/fastest first
            create_gemini_provider(),
            create_cerebras_provider(),
        ],
        fallback_llm_model=GPT4OMiniLLMModel(),
    )

    manager = LLMManager()
    manager.set_classification_router(router)

    return PostClassifier(router)