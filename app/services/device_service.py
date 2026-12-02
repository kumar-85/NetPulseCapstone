from __future__ import annotations

import structlog

from app.events import create_offline_alert
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceSummary,
    StatusUpdate,
)
from app.repositories.contracts import DeviceRepository

logger = structlog.get_logger(__name__)


class DeviceAlreadyExistsError(Exception):
    def __init__(self, device_id: str) -> None:
        self.device_id = device_id
        super().__init__(f"Device {device_id} already exists")


class DeviceNotFoundError(Exception):
    def __init__(self, device_id: str) -> None:
        self.device_id = device_id
        super().__init__(f"Device {device_id} was not found")


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self._repository = repository

    def register(self, payload: DeviceCreate) -> DeviceResponse:
        if self._repository.get_device(payload.device_id) is not None:
            raise DeviceAlreadyExistsError(payload.device_id)
        device = self._repository.add_device(payload)
        logger.info("device_registered", device_id=device.device_id)
        return device

    def list(self) -> list[DeviceResponse]:
        return self._repository.list_devices()

    def get_device_summary(self) -> DeviceSummary:
        devices = self._repository.list_devices()
        status_counts = {
            device_status: sum(device.status == device_status for device in devices)
            for device_status in ("online", "offline")
        }
        device_types = {device.device_type for device in devices}

        return DeviceSummary(
            total_devices=len(devices),
            online_count=status_counts["online"],
            offline_count=status_counts["offline"],
            device_types=sorted(device_types),
        )

    def list_alerts(self) -> list[AlertResponse]:
        return self._repository.list_alerts()

    def get_device(self, device_id: str) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def get(self, device_id: str) -> DeviceResponse:
        return self.get_device(device_id)

    def update_status(
        self,
        device_id: str,
        update: StatusUpdate,
    ) -> DeviceResponse:
        device = self.get_device(device_id)
        previous_status = device.status
        transitioned_offline = device.status == "online" and update.status == "offline"

        updated_device = self._repository.update_status(device_id, update)
        if updated_device is None:
            raise DeviceNotFoundError(device_id)

        if transitioned_offline:
            create_offline_alert(self._repository, device_id)

        if updated_device.status != previous_status:
            logger.info(
                "device_status_changed",
                device_id=device_id,
                old_status=previous_status,
                new_status=updated_device.status,
            )

        return updated_device