from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.dependencies import device_service
from app.models import DeviceCreate, DeviceResponse, StatusUpdate
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError

router = APIRouter(prefix="/devices", tags=["devices"])


@router.post("", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
def create_device(payload: DeviceCreate) -> DeviceResponse:
    try:
        return device_service.create_device(payload)
    except DeviceAlreadyExistsError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Device already exists") from error


@router.get("", response_model=list[DeviceResponse])
def list_devices() -> list[DeviceResponse]:
    return device_service.list_devices()


@router.get("/{device_id}", response_model=DeviceResponse)
def get_device(device_id: UUID) -> DeviceResponse:
    try:
        return device_service.get_device(device_id)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found") from error


@router.patch("/{device_id}/status", response_model=DeviceResponse)
def update_device_status(device_id: UUID, payload: StatusUpdate) -> DeviceResponse:
    try:
        return device_service.update_status(device_id, payload.status)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found") from error