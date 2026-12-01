import asyncio
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.events import DeviceCreated, DeviceDeleted, EventBus
from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceSummary, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)
from app.services.probe import simulate_device_probe


def test_device_lifecycle_publishes_events() -> None:
    repository = InMemoryDeviceRepository()
    events = EventBus()
    received_events: list[object] = []
    events.subscribe(DeviceCreated, received_events.append)
    events.subscribe(DeviceDeleted, received_events.append)
    service = DeviceService(repository, events)

    device = service.create_device(
        DeviceCreate(
            device_id="sensor-1",
            name="Sensor",
            device_type="router",
            ip_address="192.0.2.10",
        )
    )

    assert service.get_device(device.device_id) == device
    assert service.list_devices() == [device]
    assert device.status == "online"
    service.delete_device(device.device_id)

    assert service.list_devices() == []
    assert [type(event) for event in received_events] == [DeviceCreated, DeviceDeleted]


def test_missing_device_raises_not_found() -> None:
    service = DeviceService(InMemoryDeviceRepository(), EventBus())

    with pytest.raises(DeviceNotFoundError):
        service.get("unknown-device")


def test_register_rejects_duplicate_device_ids() -> None:
    service = DeviceService(InMemoryDeviceRepository())
    device = DeviceResponse(
        device_id="sensor-2",
        name="Sensor",
        device_type="server",
        ip_address="192.0.2.15",
        status="online",
    )
    service.register(device)

    with pytest.raises(DeviceAlreadyExistsError):
        service.register(device)


def test_offline_alert_hook_only_runs_on_online_to_offline_transition(monkeypatch) -> None:
    import app.services.device_service as device_service_module

    calls: list[tuple[InMemoryDeviceRepository, str]] = []
    monkeypatch.setattr(
        device_service_module,
        "create_offline_alert",
        lambda repository, device_id: calls.append((repository, device_id)),
    )
    repository = InMemoryDeviceRepository()
    service = DeviceService(repository)
    initially_offline = DeviceResponse(
        device_id="offline-1",
        name="Offline server",
        device_type="server",
        ip_address="192.0.2.16",
        status="offline",
    )
    online = DeviceResponse(
        device_id="online-1",
        name="Online router",
        device_type="router",
        ip_address="192.0.2.17",
        status="online",
    )
    service.register(initially_offline)
    service.register(online)

    service.update_status(initially_offline.device_id, "offline")
    assert calls == []

    service.update_status(online.device_id, "offline")
    service.update_status(online.device_id, "offline")
    assert calls == [(repository, online.device_id)]


def test_update_status_for_missing_device_raises_not_found() -> None:
    service = DeviceService(InMemoryDeviceRepository())

    with pytest.raises(DeviceNotFoundError):
        service.update_status("unknown-device", "offline")


def test_empty_device_summary() -> None:
    service = DeviceService(InMemoryDeviceRepository())

    assert service.get_device_summary() == DeviceSummary(
        total_devices=0,
        online_count=0,
        offline_count=0,
        device_types=[],
    )


def test_populated_device_summary_counts_and_sorts_types() -> None:
    service = DeviceService(InMemoryDeviceRepository())
    service.register(
        DeviceResponse(
            device_id="switch-1",
            name="Floor Switch",
            device_type="switch",
            ip_address="192.168.10.2",
            status="online",
        )
    )
    service.register(
        DeviceResponse(
            device_id="router-1",
            name="Branch Router",
            device_type="router",
            ip_address="192.168.10.1",
            status="online",
        )
    )
    service.update_status("switch-1", "offline")

    summary = service.get_device_summary()

    assert summary.total_devices == 2
    assert summary.online_count == 1
    assert summary.offline_count == 1
    assert summary.device_types == ["router", "switch"]


def test_simulated_device_probe_returns_expected_result() -> None:
    result = asyncio.run(simulate_device_probe("RTR-101"))

    assert result == {
        "device_id": "RTR-101",
        "reachable": True,
        "simulated": True,
    }


@pytest.mark.parametrize("ip_address", ["not-an-ip", "2001:db8::1", "192.0.2.999"])
def test_device_models_reject_non_ipv4_addresses(ip_address: str) -> None:
    with pytest.raises(ValidationError):
        DeviceCreate(
            device_id="sensor-3",
            name="Sensor",
            device_type="server",
            ip_address=ip_address,
        )


def test_device_models_validate_device_type_and_status() -> None:
    with pytest.raises(ValidationError):
        DeviceCreate(
            device_id="sensor-4",
            name="Sensor",
            device_type="access-point",
            ip_address="192.0.2.10",
        )

    with pytest.raises(ValidationError):
        StatusUpdate(status="maintenance")

    response = DeviceResponse(
        device_id="sensor-5",
        name="Sensor",
        device_type="switch",
        ip_address="192.0.2.10",
        status="offline",
    )
    assert response.status == "offline"


def test_repository_returns_copies_and_keeps_alerts_in_memory() -> None:
    repository = InMemoryDeviceRepository()
    device = DeviceResponse(
        device_id="edge-router",
        name="Edge Router",
        device_type="router",
        ip_address="192.0.2.1",
        status="online",
    )
    repository.add_device(device)
    device.name = "Changed input"

    retrieved_device = repository.get_device(device.device_id)
    assert retrieved_device is not None
    retrieved_device.name = "Changed read"
    assert repository.get_device(device.device_id).name == "Edge Router"

    updated_device = repository.update_status(device.device_id, "offline")
    assert updated_device is not None
    assert updated_device.status == "offline"

    alert = AlertResponse(
        device_id=device.device_id,
        message="Device went offline",
        timestamp=datetime.now(timezone.utc),
    )
    repository.save_alert(alert)
    alert.message = "Changed input"
    returned_alert = repository.list_alerts()[0]
    returned_alert.message = "Changed read"

    assert repository.list_alerts()[0].message == "Device went offline"