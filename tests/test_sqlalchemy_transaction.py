from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.db import database
from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from app.models import AlertResponse, DeviceCreate, StatusUpdate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository


@pytest.fixture
def sqlite_session_factory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[sessionmaker[Session]]:
    test_engine = create_engine(
        f"sqlite:///{tmp_path / 'transaction.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=test_engine)
    factory = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(database, "SessionLocal", factory)

    yield factory

    test_engine.dispose()


def test_failed_unit_of_work_rolls_back_device_and_alert_together(
    sqlite_session_factory: sessionmaker[Session],
) -> None:
    device_id = "RTR-ROLLBACK-1"

    with sqlite_session_factory() as setup_session:
        setup_repository = SQLAlchemyDeviceRepository(setup_session)
        setup_repository.add_device(
            DeviceCreate(
                device_id=device_id,
                name="Rollback Router",
                device_type="router",
                ip_address="192.168.10.81",
                status="online",
            )
        )
        setup_session.commit()

    session_dependency = database.get_session()
    request_session = next(session_dependency)
    repository = SQLAlchemyDeviceRepository(request_session)
    repository.update_status(device_id, StatusUpdate(status="offline"))
    repository.save_alert(
        AlertResponse(
            device_id=device_id,
            message=f"Device {device_id} went offline.",
            timestamp=datetime.now(timezone.utc),
        )
    )

    with pytest.raises(RuntimeError, match="simulated request failure"):
        session_dependency.throw(RuntimeError("simulated request failure"))

    with sqlite_session_factory() as verification_session:
        stored_device = verification_session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        stored_alerts = verification_session.scalars(
            select(AlertRow).where(AlertRow.device_id == device_id)
        ).all()

    assert stored_device is not None
    assert stored_device.status == "online"
    assert stored_alerts == []