import pytest

import app.db.database as database
from app.models import DeviceCreate, DeviceResponse
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


def test_sqlalchemy_repository_persists_status_and_single_alert(sqlite_session_factory) -> None:
    with sqlite_session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        service = DeviceService(repository)
        device = service.create_device(
            DeviceCreate(
                device_id="RTR-101",
                name="Branch Router",
                device_type="router",
                ip_address="192.168.10.1",
                status="online",
            )
        )
        assert service.get_device(device.device_id) == device
        assert service.list() == [device]

        service.update_status(device.device_id, "offline")
        service.update_status(device.device_id, "offline")
        assert len(repository.list_alerts()) == 1
        session.commit()

    with sqlite_session_factory() as new_session:
        repository = SQLAlchemyDeviceRepository(new_session)
        stored_device = repository.get_device("RTR-101")
        assert stored_device is not None
        assert stored_device.status == "offline"
        assert len(repository.list_alerts()) == 1


def test_service_domain_errors_with_sqlalchemy_repository(sqlite_session_factory) -> None:
    with sqlite_session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.create_device(
            DeviceCreate(
                device_id="SW-102",
                name="Floor Switch",
                device_type="switch",
                ip_address="192.168.10.2",
            )
        )
        session.commit()

    with sqlite_session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        duplicate = DeviceResponse(
            device_id="SW-102",
            name="Duplicate Switch",
            device_type="switch",
            ip_address="192.168.10.3",
            status="online",
        )
        with pytest.raises(DeviceAlreadyExistsError):
            service.register(duplicate)
        with pytest.raises(DeviceNotFoundError):
            service.get_device("missing-device")
        with pytest.raises(DeviceNotFoundError):
            service.update_status("missing-device", "offline")


def test_get_session_commits_on_success(sqlite_session_factory, monkeypatch) -> None:
    monkeypatch.setattr(database, "SessionLocal", sqlite_session_factory)
    session_dependency = database.get_session()
    session = next(session_dependency)
    service = DeviceService(SQLAlchemyDeviceRepository(session))
    service.create_device(
        DeviceCreate(
            device_id="COMMIT-1",
            name="Committed Device",
            device_type="server",
            ip_address="192.168.10.3",
        )
    )

    with pytest.raises(StopIteration):
        next(session_dependency)

    with sqlite_session_factory() as new_session:
        assert SQLAlchemyDeviceRepository(new_session).get_device("COMMIT-1") is not None


def test_get_session_rolls_back_status_and_alert_together(
    sqlite_session_factory,
    monkeypatch,
) -> None:
    with sqlite_session_factory() as session:
        DeviceService(SQLAlchemyDeviceRepository(session)).create_device(
            DeviceCreate(
                device_id="ROLLBACK-1",
                name="Rollback Router",
                device_type="router",
                ip_address="192.168.10.4",
            )
        )
        session.commit()

    monkeypatch.setattr(database, "SessionLocal", sqlite_session_factory)
    session_dependency = database.get_session()
    session = next(session_dependency)
    repository = SQLAlchemyDeviceRepository(session)
    DeviceService(repository).update_status("ROLLBACK-1", "offline")
    assert repository.get_device("ROLLBACK-1").status == "offline"
    assert len(repository.list_alerts()) == 1

    with pytest.raises(RuntimeError, match="injected failure"):
        session_dependency.throw(RuntimeError("injected failure"))

    with sqlite_session_factory() as new_session:
        repository = SQLAlchemyDeviceRepository(new_session)
        stored_device = repository.get_device("ROLLBACK-1")
        assert stored_device is not None
        assert stored_device.status == "online"
        assert repository.list_alerts() == []