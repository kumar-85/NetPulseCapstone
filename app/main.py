from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import re
import time
from uuid import uuid4

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response
import structlog
from structlog.contextvars import bind_contextvars, clear_contextvars

from app.db.database import create_db_tables
from app.logging_config import configure_logging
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
	configure_logging()
	create_db_tables()
	yield


app = FastAPI(title="NetPulse API", lifespan=lifespan)

_REQUEST_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}")
logger = structlog.get_logger(__name__)


def _request_path(request: Request) -> str:
	route = request.scope.get("route")
	route_path = getattr(route, "path", None)
	return route_path if isinstance(route_path, str) else request.url.path


@app.exception_handler(DeviceAlreadyExistsError)
async def handle_device_already_exists(
	request: Request,
	error: DeviceAlreadyExistsError,
) -> JSONResponse:
	logger.warning(
		"domain_error",
		error_type=type(error).__name__,
		device_id=error.device_id,
	)
	return JSONResponse(
		status_code=status.HTTP_409_CONFLICT,
		content={"detail": str(error)},
	)


@app.exception_handler(DeviceNotFoundError)
async def handle_device_not_found(
	request: Request,
	error: DeviceNotFoundError,
) -> JSONResponse:
	logger.warning(
		"domain_error",
		error_type=type(error).__name__,
		device_id=error.device_id,
	)
	return JSONResponse(
		status_code=status.HTTP_404_NOT_FOUND,
		content={"detail": str(error)},
	)


@app.middleware("http")
async def add_request_id(
	request: Request,
	call_next: RequestResponseEndpoint,
) -> Response:
	clear_contextvars()
	client_request_id = request.headers.get("X-Request-ID", "")
	request_id = (
		client_request_id
		if _REQUEST_ID_PATTERN.fullmatch(client_request_id)
		else uuid4().hex
	)
	bind_contextvars(request_id=request_id)
	started_at = time.perf_counter()
	status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
	try:
		response = await call_next(request)
		status_code = response.status_code
		response.headers["X-Request-ID"] = request_id
		return response
	except Exception as error:
		logger.exception(
			"request_failed",
			exception_type=type(error).__name__,
			request_id=request_id,
			method=request.method,
			path=_request_path(request),
		)
		raise
	finally:
		logger.info(
			"request_completed",
			request_id=request_id,
			method=request.method,
			path=_request_path(request),
			status_code=status_code,
			duration_ms=round((time.perf_counter() - started_at) * 1000, 3),
		)
		clear_contextvars()


app.include_router(devices_router)
app.include_router(alerts_router)
app.include_router(health_router)