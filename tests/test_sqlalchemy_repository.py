from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.database import Base
from app.models import DeviceCreate, StatusUpdate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def session_factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    test_engine = create_engine(
        f"sqlite:///{tmp_path / 'repository.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=test_engine)
    factory = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)

    try:
        yield factory
    finally:
        test_engine.dispose()


def make_device(
    device_id: str,
    name: str,
    device_type: str,
    ip_address: str,
) -> DeviceCreate:
    return DeviceCreate(
        device_id=device_id,
        name=name,
        device_type=device_type,
        ip_address=ip_address,
    )


def test_sqlalchemy_crud_summary_and_domain_errors(
    session_factory: sessionmaker[Session],
) -> None:
    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        router = make_device("RTR-DB-1", "Branch Router", "router", "192.168.10.1")
        backup_router = make_device(
            "RTR-DB-2",
            "Backup Router",
            "router",
            "192.168.10.2",
        )
        switch = make_device("SW-DB-1", "Floor Switch", "switch", "192.168.10.3")

        service.register(router)
        service.register(backup_router)
        service.register(switch)
        service.update_status("SW-DB-1", StatusUpdate(status="offline"))

        assert service.get("RTR-DB-1").name == "Branch Router"
        assert len(service.list()) == 3
        assert service.get_device_summary().model_dump() == {
            "total_devices": 3,
            "online_count": 2,
            "offline_count": 1,
            "device_types": ["router", "switch"],
        }

        with pytest.raises(DeviceAlreadyExistsError):
            service.register(router)
        with pytest.raises(DeviceNotFoundError):
            service.get("RTR-MISSING")

        session.commit()


def test_offline_transition_persists_one_alert_across_sessions(
    session_factory: sessionmaker[Session],
) -> None:
    device_id = "RTR-ALERT-DB-1"

    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register(
            make_device(device_id, "Alert Router", "router", "192.168.10.11")
        )
        offline_update = StatusUpdate(status="offline")
        service.update_status(device_id, offline_update)
        service.update_status(device_id, offline_update)
        session.commit()

    with session_factory() as verification_session:
        repository = SQLAlchemyDeviceRepository(verification_session)
        device = repository.get_device(device_id)
        alerts = repository.list_alerts()

    assert device is not None
    assert device.status == "offline"
    assert [alert.device_id for alert in alerts] == [device_id]