import instructor
from openai import AsyncOpenAI

from service.app_src.commons.service_logger import setup_logger
from service.app_src.config.config_keys import OPENAI_API_KEY
from service.app_src.config.config_loader import fetch_key_value
from service.app_src.llm.llm_model.base_llm_model import LLMModel

logger = setup_logger()

class GPT4OMiniLLMModel(LLMModel):

    def __init__(self):
        self.temperature: int = 0
        self.llm_model_name: str = "gpt-4o-mini"
        self.time_out_seconds: int = 30

    def get_model_name(self) -> str:
        return self.llm_model_name

    def get_temperature(self) -> float:
        return self.temperature

    def initialize_model(self):
        try:
            open_api_key = fetch_key_value(OPENAI_API_KEY, str)
            if not open_api_key:
                raise ValueError("API key is not provided")
            client = instructor.patch(AsyncOpenAI(api_key=open_api_key))
            return client
        except Exception as e:
            logger.error(f"Error initializing {self.get_model_name()}", exc_info=True)
            raise