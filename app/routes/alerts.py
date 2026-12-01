from fastapi import APIRouter

from app.dependencies import device_repository
from app.models import AlertResponse

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertResponse])
def list_alerts() -> list[AlertResponse]:
    return device_repository.list_alerts()