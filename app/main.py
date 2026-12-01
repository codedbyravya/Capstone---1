from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.db.database import create_tables
from app.routes.alerts import router as alerts_router
from app.routes.devices import router as devices_router
from app.routes.health import router as health_router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError

@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
	create_tables()
	yield


app = FastAPI(title="Device API", lifespan=lifespan)
app.include_router(devices_router)
app.include_router(alerts_router)
app.include_router(health_router)


@app.exception_handler(DeviceAlreadyExistsError)
async def device_already_exists_handler(
	request: Request,
	error: DeviceAlreadyExistsError,
) -> JSONResponse:
	return JSONResponse(
		status_code=409,
		content={"detail": f"Device '{error}' already exists"},
	)


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(
	request: Request,
	error: DeviceNotFoundError,
) -> JSONResponse:
	return JSONResponse(
		status_code=404,
		content={"detail": f"Device '{error}' not found"},
	)