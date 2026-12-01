from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable

from app.models import AlertResponse
from app.repositories.contracts import DeviceRepository


def create_offline_alert(repository: DeviceRepository, device_id: str) -> None:
    repository.save_alert(
        AlertResponse(
            device_id=device_id,
            message=f"Device {device_id} went offline",
            timestamp=datetime.now(timezone.utc),
        )
    )


@dataclass(frozen=True)
class DeviceCreated:
    device_id: str
    occurred_at: datetime


@dataclass(frozen=True)
class DeviceDeleted:
    device_id: str
    occurred_at: datetime


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[type, list[Callable[[object], None]]] = defaultdict(list)

    def subscribe(self, event_type: type, handler: Callable[[object], None]) -> None:
        self._handlers[event_type].append(handler)

    def publish(self, event: object) -> None:
        for handler in self._handlers[type(event)]:
            handler(event)