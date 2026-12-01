from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from typing import Callable
from uuid import UUID

from app.repositories.device_repository import InMemoryDeviceRepository


def create_offline_alert(repository: InMemoryDeviceRepository, device_id: UUID) -> None:
    # TODO: Implement offline alert creation in Step 6.
    pass


@dataclass(frozen=True)
class DeviceCreated:
    device_id: UUID
    occurred_at: datetime


@dataclass(frozen=True)
class DeviceDeleted:
    device_id: UUID
    occurred_at: datetime


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[type, list[Callable[[object], None]]] = defaultdict(list)

    def subscribe(self, event_type: type, handler: Callable[[object], None]) -> None:
        self._handlers[event_type].append(handler)

    def publish(self, event: object) -> None:
        for handler in self._handlers[type(event)]:
            handler(event)