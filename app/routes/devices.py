import structlog

from fastapi import APIRouter, Depends, status

from app.models import DeviceCreate, DeviceResponse, DeviceSummary, StatusUpdate
from app.routes.dependencies import get_device_service
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe

router = APIRouter(prefix="/devices", tags=["devices"])
logger = structlog.get_logger(__name__)


@router.post(
    "",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_409_CONFLICT: {
            "description": "A device with this ID already exists.",
            "content": {
                "application/json": {
                    "example": {"detail": "Device RTR-101 already exists"}
                }
            },
        }
    },
)
def create_device(
    payload: DeviceCreate,
    service: DeviceService = Depends(get_device_service),
) -> DeviceResponse:
    logger.info("device_registration_requested", device_id=payload.device_id)
    return service.register(payload)


@router.get("", response_model=list[DeviceResponse])
def list_devices(
    service: DeviceService = Depends(get_device_service),
) -> list[DeviceResponse]:
    return service.list()


@router.get("/summary", response_model=DeviceSummary)
def get_device_summary(
    service: DeviceService = Depends(get_device_service),
) -> DeviceSummary:
    return service.get_device_summary()


@router.get("/{device_id}/probe")
async def probe_device(
    device_id: str,
    service: DeviceService = Depends(get_device_service),
) -> dict[str, str | bool]:
    service.get_device(device_id)
    return await simulate_device_probe(device_id)


@router.get(
    "/{device_id}",
    response_model=DeviceResponse,
    responses={
        status.HTTP_404_NOT_FOUND: {
            "description": "No device exists with this ID.",
            "content": {
                "application/json": {
                    "example": {"detail": "Device RTR-101 was not found"}
                }
            },
        }
    },
)
def get_device(
    device_id: str,
    service: DeviceService = Depends(get_device_service),
) -> DeviceResponse:
    return service.get_device(device_id)


@router.patch(
    "/{device_id}/status",
    response_model=DeviceResponse,
    responses={
        status.HTTP_404_NOT_FOUND: {
            "description": "No device exists with this ID.",
            "content": {
                "application/json": {
                    "example": {"detail": "Device RTR-101 was not found"}
                }
            },
        }
    },
)
def update_device_status(
    device_id: str,
    payload: StatusUpdate,
    service: DeviceService = Depends(get_device_service),
) -> DeviceResponse:
    return service.update_status(device_id, payload)