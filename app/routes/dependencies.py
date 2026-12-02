from typing import Annotated

from fastapi import Depends

from app.db.database import DatabaseSession, get_session
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService


def get_device_service(
    session: Annotated[DatabaseSession, Depends(get_session, scope="function")],
) -> DeviceService:
    return DeviceService(SQLAlchemyDeviceRepository(session))