import instructor
from openai import AsyncOpenAI

from service.app_src.commons.circuit_breaker import CircuitBreaker
from service.app_src.config.config_keys import GEMINI_API_KEY
from service.app_src.config.config_loader import fetch_key_value
from service.app_src.llm.free_tier_llms.free_tier_llm_provider import FreeTierLLMProvider
from service.app_src.llm.free_tier_llms.llm_rate_budget import LLMRateBudget

_MODEL_NAME = "gemma-4-31b-it"
_RPM_LIMIT = 15
_RPD_LIMIT = 1500
_CIRCUIT_BREAKER_COOLDOWN_SECONDS = 60


def create_gemini_provider() -> FreeTierLLMProvider:
    api_key = fetch_key_value(GEMINI_API_KEY, str)
    client = instructor.from_openai(AsyncOpenAI(
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
        api_key=api_key
    ))
    return FreeTierLLMProvider(
        model_name=_MODEL_NAME,
        llm_client=client,
        rate_budget=LLMRateBudget(_RPM_LIMIT, _RPD_LIMIT),
        circuit_breaker=CircuitBreaker(_CIRCUIT_BREAKER_COOLDOWN_SECONDS),
        temperature=0,
        max_retries=1,
    )