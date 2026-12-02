from fastapi import APIRouter, Depends

from app.models import AlertResponse
from app.routes.dependencies import get_device_service
from app.services.device_service import DeviceService

router = APIRouter(tags=["alerts"])


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts(
    service: DeviceService = Depends(get_device_service),
) -> list[AlertResponse]:
    return service.list_alerts()