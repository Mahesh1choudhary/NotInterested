import instructor
from openai import AsyncOpenAI

from service.app_src.commons.circuit_breaker import CircuitBreaker
from service.app_src.config.config_keys import GROQ_API_KEY
from service.app_src.config.config_loader import fetch_key_value
from service.app_src.llm.free_tier_llms.free_tier_llm_provider import FreeTierLLMProvider
from service.app_src.llm.free_tier_llms.llm_rate_budget import LLMRateBudget

_MODEL_NAME = "llama-3.1-8b-instant"
_RPM_LIMIT = 30
_RPD_LIMIT = 14000
_CIRCUIT_BREAKER_COOLDOWN_SECONDS = 60


def create_groq_provider() -> FreeTierLLMProvider:
    api_key = fetch_key_value(GROQ_API_KEY, str)
    client = instructor.from_openai(AsyncOpenAI(base_url="https://api.groq.com/openai/v1", api_key=api_key))
    return FreeTierLLMProvider(
        model_name=_MODEL_NAME,
        llm_client=client,
        rate_budget=LLMRateBudget(_RPM_LIMIT, _RPD_LIMIT),
        circuit_breaker=CircuitBreaker(_CIRCUIT_BREAKER_COOLDOWN_SECONDS),
        temperature=0,
        max_retries=1,
    )