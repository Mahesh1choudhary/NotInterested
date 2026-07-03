import openai
from typing import Any
from instructor.core import InstructorRetryException
from tenacity import AsyncRetrying, stop_after_attempt, wait_exponential, retry_if_exception

from service.app_src.commons.circuit_breaker import CircuitBreaker
from service.app_src.llm.free_tier_llms.llm_rate_budget import LLMRateBudget


class ProviderUnavailableError(Exception):
    pass


class FreeTierLLMProvider:
    def __init__(self, model_name: str, llm_client, rate_budget: LLMRateBudget, circuit_breaker: CircuitBreaker, temperature: float = 0, max_retries: int = 1, rate_limit_exception_types: tuple = (openai.RateLimitError,)) -> None:
        self._model_name:str = model_name
        self._llm_client = llm_client  # instructor client
        self._rate_budget: LLMRateBudget = rate_budget
        self._circuit_breaker: CircuitBreaker = circuit_breaker
        self._temperature: float = temperature
        self._max_retries:int = max_retries
        self._rate_limit_exception_types: tuple = rate_limit_exception_types # different llms have different rate limiting errors

    def _is_rate_limit_error(self, exc: Exception) -> bool:
        if isinstance(exc, self._rate_limit_exception_types):
            return True
        # check chained exception (__cause__ set via `raise X from Y`)
        cause = getattr(exc, '__cause__', None) or getattr(exc, '__context__', None)
        if cause is not None and isinstance(cause, self._rate_limit_exception_types):
            return True
        # check args[0] (InstructorRetryException stores original exception here)
        args = getattr(exc, 'args', ())
        return bool(args) and isinstance(args[0], self._rate_limit_exception_types)

    @property
    def get_model_name(self) -> str:
        return self._model_name

    async def call_llm(self, response_model: Any, messages: list) -> Any:
        if self._circuit_breaker.is_circuit_open():
            raise ProviderUnavailableError("Circuit is open")

        try:
            async for attempt in AsyncRetrying(
                retry=retry_if_exception(lambda exc: not isinstance(exc, (ProviderUnavailableError, InstructorRetryException, *self._rate_limit_exception_types))),
                stop=stop_after_attempt(1 + self._max_retries),
                wait=wait_exponential(multiplier=0.5, min=0.5, max=5),
                reraise=True
            ):
                with attempt:
                    if not self._rate_budget.consume_capacity_if_available():
                        raise ProviderUnavailableError("Rate budget exhausted")
                    result = await self._llm_client.chat.completions.create(
                        model=self._model_name,
                        temperature=self._temperature,
                        response_model=response_model,
                        messages=messages,
                        max_retries=0  # 0 so that counter can keep correct track
                    )
                    self._circuit_breaker.on_success()
                    return result
        except ProviderUnavailableError:
            raise
        except Exception as e:
            if self._is_rate_limit_error(e):
                self._circuit_breaker.on_failure()
                raise ProviderUnavailableError("Rate limited by provider")
            raise ProviderUnavailableError(f"Provider failed after {1 + self._max_retries} attempts: {e}")