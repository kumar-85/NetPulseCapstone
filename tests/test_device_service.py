import pytest

from app.models import DeviceCreate, DeviceStatus, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def repository() -> InMemoryDeviceRepository:
    return InMemoryDeviceRepository()


@pytest.fixture
def service(repository: InMemoryDeviceRepository) -> DeviceService:
    return DeviceService(repository)


def make_device(
    *,
    device_id: str = "RTR-101",
    status: DeviceStatus = "online",
) -> DeviceCreate:
    return DeviceCreate(
        device_id=device_id,
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
        status=status,
    )


def test_register_device(service: DeviceService) -> None:
    device = service.register(make_device())

    assert device.device_id == "RTR-101"
    assert device.status == "online"
    assert service.list() == [device]
    assert service.get("RTR-101") == device


def test_register_duplicate_device_raises_error(service: DeviceService) -> None:
    service.register(make_device())

    with pytest.raises(DeviceAlreadyExistsError):
        service.register(make_device())


def test_missing_device_raises_error(service: DeviceService) -> None:
    with pytest.raises(DeviceNotFoundError):
        service.get("RTR-404")

    with pytest.raises(DeviceNotFoundError):
        service.update_status("RTR-404", StatusUpdate(status="offline"))


def test_initial_offline_registration_does_not_create_alert(
    service: DeviceService,
) -> None:
    device = service.register(make_device(status="offline"))

    assert device.status == "offline"
    assert service.list_alerts() == []


def test_online_to_offline_transition_creates_one_alert(
    service: DeviceService,
) -> None:
    service.register(make_device())

    updated_device = service.update_status(
        "RTR-101",
        StatusUpdate(status="offline"),
    )
    alerts = service.list_alerts()

    assert updated_device.status == "offline"
    assert len(alerts) == 1
    assert alerts[0].device_id == "RTR-101"
    assert alerts[0].message == "Device RTR-101 went offline."
    assert alerts[0].timestamp.utcoffset() is not None


def test_repeated_offline_update_does_not_create_another_alert(
    service: DeviceService,
) -> None:
    service.register(make_device())
    offline_update = StatusUpdate(status="offline")

    service.update_status("RTR-101", offline_update)
    service.update_status("RTR-101", offline_update)

    assert len(service.list_alerts()) == 1


def test_empty_device_summary(service: DeviceService) -> None:
    summary = service.get_device_summary()

    assert summary.model_dump() == {
        "total_devices": 0,
        "online_count": 0,
        "offline_count": 0,
        "device_types": [],
    }


def test_device_summary_counts_statuses_and_unique_types(
    service: DeviceService,
) -> None:
    service.register(make_device())
    service.register(
        DeviceCreate(
            device_id="RTR-102",
            name="Backup Router",
            device_type="router",
            ip_address="192.168.10.3",
        )
    )
    service.register(
        DeviceCreate(
            device_id="SW-101",
            name="Core Switch",
            device_type="switch",
            ip_address="192.168.10.2",
        )
    )
    service.update_status("SW-101", StatusUpdate(status="offline"))

    summary = service.get_device_summary()

    assert summary.model_dump() == {
        "total_devices": 3,
        "online_count": 2,
        "offline_count": 1,
        "device_types": ["router", "switch"],
    }