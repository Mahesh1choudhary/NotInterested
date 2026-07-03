import threading

from service.app_src.llm.free_tier_llms.llm_router import LLMRouter


class LLMManager():
    _thread_local = threading.local() # each thread will have different instances

    def __new__(cls, *args, **kwargs):
        if not hasattr(cls._thread_local, "instance"):
           cls._thread_local.instance = super(LLMManager, cls).__new__(cls)

        return cls._thread_local.instance

    def __init__(self):
        if not hasattr(self, '_initialized'):
            self._initialized = True
            self.classification_router:LLMRouter = None


    def set_classification_router(self, model:LLMRouter):
        self.classification_router = model


    def get_classification_router(self) -> LLMRouter:
        if self.classification_router is None:
            raise ValueError("classification_router is not set")
        return self.classification_router