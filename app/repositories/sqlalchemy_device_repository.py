from datetime import timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate


class SQLAlchemyDeviceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add_device(self, payload: DeviceCreate) -> DeviceResponse:
        row = DeviceRow(**payload.model_dump())
        self._session.add(row)
        self._session.flush()
        return self._to_device_response(row)

    def list_devices(self) -> list[DeviceResponse]:
        rows = self._session.scalars(
            select(DeviceRow).order_by(DeviceRow.device_id)
        ).all()
        return [self._to_device_response(row) for row in rows]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        row = self._session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        return self._to_device_response(row) if row is not None else None

    def update_status(
        self,
        device_id: str,
        update: StatusUpdate,
    ) -> DeviceResponse | None:
        row = self._session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        if row is None:
            return None

        row.status = update.status
        return self._to_device_response(row)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        row = AlertRow(
            device_id=alert.device_id,
            message=alert.message,
            timestamp=alert.timestamp,
        )
        self._session.add(row)
        return alert.model_copy(deep=True)

    def list_alerts(self) -> list[AlertResponse]:
        rows = self._session.scalars(select(AlertRow).order_by(AlertRow.id)).all()
        return [self._to_alert_response(row) for row in rows]

    @staticmethod
    def _to_device_response(row: DeviceRow) -> DeviceResponse:
        return DeviceResponse.model_validate(
            {
                "device_id": row.device_id,
                "name": row.name,
                "device_type": row.device_type,
                "ip_address": row.ip_address,
                "status": row.status,
            }
        )

    @staticmethod
    def _to_alert_response(row: AlertRow) -> AlertResponse:
        timestamp = row.timestamp
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)

        return AlertResponse(
            device_id=row.device_id,
            message=row.message,
            timestamp=timestamp,
        )