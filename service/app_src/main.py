from contextlib import asynccontextmanager

from fastapi import FastAPI
import uvicorn

from service.app_src.controllers.classification_controller import router as classification_router
from service.app_src.commons.service_logger import setup_logger
from service.app_src.llm.llm_setup import initialize_llm_stack
from service.app_src.services.classification_service import ClassificationService
from service.app_src.storage.classification_store import InMemoryClassificationStore

logger = setup_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    post_classifier = initialize_llm_stack()
    classification_store = InMemoryClassificationStore()
    app.state.classification_service = ClassificationService(post_classifier, classification_store)
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="NotInterested Service", lifespan=lifespan)
    app.include_router(classification_router)
    return app


def print_routes(app: FastAPI) -> None:
    print("Registered Routes:")
    for route in app.routes:
        print(f"Path: {getattr(route, 'path')}, Methods: {getattr(route, 'methods')}")


app = create_app()


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "version": "1.0.0"
    }


print_routes(app)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8009, reload=False)