from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.db.database import create_db_tables
from app.routes.alerts import router as alerts_router
from app.routes.devices import router as devices_router
from app.routes.health import router as health_router
from app.services.device_service import (
	DeviceAlreadyExistsError,
	DeviceNotFoundError,
	DeviceService,
)

@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
	create_db_tables()
	yield


app = FastAPI(title="NetPulse API", lifespan=lifespan)


@app.exception_handler(DeviceAlreadyExistsError)
async def handle_device_already_exists(
	request: Request,
	error: DeviceAlreadyExistsError,
) -> JSONResponse:
	return JSONResponse(
		status_code=status.HTTP_409_CONFLICT,
		content={"detail": str(error)},
	)


@app.exception_handler(DeviceNotFoundError)
async def handle_device_not_found(
	request: Request,
	error: DeviceNotFoundError,
) -> JSONResponse:
	return JSONResponse(
		status_code=status.HTTP_404_NOT_FOUND,
		content={"detail": str(error)},
	)


app.include_router(devices_router)
app.include_router(alerts_router)
app.include_router(health_router)