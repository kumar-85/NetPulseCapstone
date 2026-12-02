from fastapi import FastAPI

from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes.alerts import router as alerts_router
from app.routes.devices import router as devices_router
from app.routes.health import router as health_router
from app.services.device_service import DeviceService

app = FastAPI(title="NetPulse API")
device_repository = InMemoryDeviceRepository()
device_service = DeviceService(repository=device_repository)
app.state.device_service = device_service
app.include_router(devices_router)
app.include_router(alerts_router)
app.include_router(health_router)