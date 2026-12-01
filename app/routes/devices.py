from fastapi import APIRouter, status

from fastapi import Depends

from app.dependencies import get_device_service, get_existing_device
from app.models import DeviceCreate, DeviceResponse, DeviceSummary, ProbeResponse, StatusUpdate
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe

router = APIRouter(prefix="/devices", tags=["devices"])


@router.post("", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
def create_device(
    payload: DeviceCreate,
    service: DeviceService = Depends(get_device_service),
) -> DeviceResponse:
    return service.create_device(payload)


@router.get("", response_model=list[DeviceResponse])
def list_devices(
    service: DeviceService = Depends(get_device_service),
) -> list[DeviceResponse]:
    return service.list_devices()


@router.get("/summary", response_model=DeviceSummary)
def get_device_summary(
    service: DeviceService = Depends(get_device_service),
) -> DeviceSummary:
    return service.get_device_summary()


@router.get("/{device_id}", response_model=DeviceResponse)
def get_device(
    device_id: str,
    service: DeviceService = Depends(get_device_service),
) -> DeviceResponse:
    return service.get_device(device_id)


@router.patch("/{device_id}/status", response_model=DeviceResponse)
def update_device_status(
    device_id: str,
    payload: StatusUpdate,
    service: DeviceService = Depends(get_device_service),
) -> DeviceResponse:
    return service.update_status(device_id, payload.status)


@router.get("/{device_id}/probe", response_model=ProbeResponse)
async def probe_device(
    device_id: str,
    _: DeviceResponse = Depends(get_existing_device),
) -> dict[str, str | bool]:
    return await simulate_device_probe(device_id)