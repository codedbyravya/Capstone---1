from typing import Any

from fastapi import Depends

from app.db.database import get_session
from app.models import DeviceResponse
from app.repositories.contracts import DeviceRepository
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService


def get_device_repository(
	session: Any = Depends(get_session, scope="function"),
) -> DeviceRepository:
	return SQLAlchemyDeviceRepository(session)


def get_device_service(
	repository: DeviceRepository = Depends(get_device_repository),
) -> DeviceService:
	return DeviceService(repository)


def get_existing_device(
	device_id: str,
	service: DeviceService = Depends(get_device_service),
) -> DeviceResponse:
	return service.get_device(device_id)