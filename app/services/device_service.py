from __future__ import annotations

from datetime import datetime, timezone

from app.events import DeviceCreated, DeviceDeleted, EventBus, create_offline_alert
from app.models import DeviceCreate, DeviceResponse, DeviceStatus, DeviceSummary
from app.repositories.contracts import DeviceRepository


class DeviceAlreadyExistsError(LookupError):
    pass


class DeviceNotFoundError(LookupError):
    pass


class DeviceService:
    def __init__(
        self,
        repository: DeviceRepository,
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

    def get_device_summary(self) -> DeviceSummary:
        devices = self._repository.list_devices()
        status_counts = {"online": 0, "offline": 0}
        device_types = set()

        for device in devices:
            status_counts[device.status] += 1
            device_types.add(device.device_type)

        return DeviceSummary(
            total_devices=len(devices),
            online_count=status_counts["online"],
            offline_count=status_counts["offline"],
            device_types=sorted(device_types),
        )

    def get(self, device_id: str) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        current_device = self.get(device_id)
        updated_device = self._repository.update_status(device_id, status)
        if updated_device is None:
            raise DeviceNotFoundError(device_id)

        if current_device.status == "online" and updated_device.status == "offline":
            create_offline_alert(self._repository, device_id)

        return updated_device

    def create_device(self, payload: DeviceCreate) -> DeviceResponse:
        device = DeviceResponse(
            device_id=payload.device_id,
            name=payload.name,
            device_type=payload.device_type,
            ip_address=payload.ip_address,
            status=payload.status,
        )
        return self.register(device)

    def list_devices(self) -> list[DeviceResponse]:
        return self.list()

    def get_device(self, device_id: str) -> DeviceResponse:
        return self.get(device_id)

    def delete_device(self, device_id: str) -> None:
        if not self._repository.delete_device(device_id):
            raise DeviceNotFoundError(device_id)
        self._events.publish(DeviceDeleted(device_id=device_id, occurred_at=datetime.now(timezone.utc)))