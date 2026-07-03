from fastapi import Request

from service.app_src.services.classification_service import ClassificationService


def get_classification_service(request: Request) -> ClassificationService:
    return request.app.state.classification_service