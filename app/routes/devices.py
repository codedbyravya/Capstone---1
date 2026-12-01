from fastapi import APIRouter, status

from app.dependencies import device_service
from app.models import DeviceCreate, DeviceResponse, DeviceSummary, ProbeResponse, StatusUpdate
from app.services.probe import simulate_device_probe

router = APIRouter(prefix="/devices", tags=["devices"])


@router.post("", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
def create_device(payload: DeviceCreate) -> DeviceResponse:
    return device_service.create_device(payload)


@router.get("", response_model=list[DeviceResponse])
def list_devices() -> list[DeviceResponse]:
    return device_service.list_devices()


@router.get("/summary", response_model=DeviceSummary)
def get_device_summary() -> DeviceSummary:
    return device_service.get_device_summary()


@router.get("/{device_id}", response_model=DeviceResponse)
def get_device(device_id: str) -> DeviceResponse:
    return device_service.get_device(device_id)


@router.patch("/{device_id}/status", response_model=DeviceResponse)
def update_device_status(device_id: str, payload: StatusUpdate) -> DeviceResponse:
    return device_service.update_status(device_id, payload.status)


@router.get("/{device_id}/probe", response_model=ProbeResponse)
async def probe_device(device_id: str) -> dict[str, str | bool]:
    device_service.get_device(device_id)
    return await simulate_device_probe(device_id)