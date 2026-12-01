from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4

from app.events import DeviceCreated, DeviceDeleted, EventBus, create_offline_alert
from app.models import DeviceCreate, DeviceResponse, DeviceStatus
from app.repositories.device_repository import InMemoryDeviceRepository


class DeviceAlreadyExistsError(LookupError):
    pass


class DeviceNotFoundError(LookupError):
    pass


class DeviceService:
    def __init__(
        self,
        repository: InMemoryDeviceRepository,
        events: EventBus | None = None,
    ) -> None:
        self._repository = repository
        self._events = events if events is not None else EventBus()

    def register(self, device: DeviceResponse) -> DeviceResponse:
        if self._repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(device.device_id)

        registered_device = self._repository.add_device(device)
        self._events.publish(
            DeviceCreated(device_id=device.device_id, occurred_at=datetime.now(timezone.utc))
        )
        return registered_device

    def list(self) -> list[DeviceResponse]:
        return self._repository.list_devices()

    def get(self, device_id: UUID) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(self, device_id: UUID, status: DeviceStatus) -> DeviceResponse:
        current_device = self.get(device_id)
        updated_device = self._repository.update_status(device_id, status)
        if updated_device is None:
            raise DeviceNotFoundError(device_id)

        if current_device.status == "online" and updated_device.status == "offline":
            create_offline_alert(self._repository, device_id)

        return updated_device

    def create_device(self, payload: DeviceCreate) -> DeviceResponse:
        device = DeviceResponse(
            device_id=uuid4(),
            name=payload.name,
            device_type=payload.device_type,
            ip_address=payload.ip_address,
            status=payload.status,
        )
        return self.register(device)

    def list_devices(self) -> list[DeviceResponse]:
        return self.list()

    def get_device(self, device_id: UUID) -> DeviceResponse:
        return self.get(device_id)

    def delete_device(self, device_id: UUID) -> None:
        if not self._repository.delete_device(device_id):
            raise DeviceNotFoundError(device_id)
        self._events.publish(DeviceDeleted(device_id=device_id, occurred_at=datetime.now(timezone.utc)))