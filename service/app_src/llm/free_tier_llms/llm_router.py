from dataclasses import dataclass
from typing import Any

from service.app_src.commons.service_logger import setup_logger
from service.app_src.llm.free_tier_llms.free_tier_llm_provider import FreeTierLLMProvider, ProviderUnavailableError
from service.app_src.llm.helpers import call_llm_with_retry
from service.app_src.llm.llm_model.base_llm_model import LLMModel

logger = setup_logger()


@dataclass
class RoutedLLMResponse:
    """Parsed LLM output plus the name of the model that actually served the
    call. The model name is needed downstream: ClassificationRecords (and
    user contributions) carry which model produced each label, so the
    consensus aggregation can weight it."""
    parsed: Any
    model_name: str


class LLMRouter:
    def __init__(self, llm_providers: list[FreeTierLLMProvider], fallback_llm_model: LLMModel):
        self._llm_providers: list[FreeTierLLMProvider] = llm_providers
        self._fallback_llm_model: LLMModel = fallback_llm_model
        self._fallback_client = fallback_llm_model.initialize_model()

    async def call(self, response_model: Any, messages: list, agent_name: str, method_name: str) -> RoutedLLMResponse:
        for llm_provider in self._llm_providers:
            try:
                result = await llm_provider.call_llm(response_model, messages)
                return RoutedLLMResponse(parsed=result, model_name=llm_provider.get_model_name)
            except ProviderUnavailableError as e:
                logger.warning(f"LLMProvider '{llm_provider.get_model_name}' unavailable: {e}. Trying next.")

        logger.warning("All free tier providers exhausted. Falling back to paid provider.")
        result = await call_llm_with_retry(
            client=self._fallback_client,
            llm_model=self._fallback_llm_model,
            response_model=response_model,
            messages=messages,
            agent_name=agent_name,
            method_name=method_name,
        )
        return RoutedLLMResponse(parsed=result, model_name=self._fallback_llm_model.get_model_name())