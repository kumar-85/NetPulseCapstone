from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import DeviceRow


def main() -> None:
    with TemporaryDirectory(prefix="netpulse-crud-") as temporary_directory:
        database_path = Path(temporary_directory) / "crud-demo.db"
        engine = create_engine(
            f"sqlite:///{database_path}",
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(bind=engine)
        DemoSession = sessionmaker(
            bind=engine,
            autoflush=False,
            expire_on_commit=False,
        )

        try:
            with DemoSession() as session:
                device = DeviceRow(
                    device_id="CRUD-DEMO-1",
                    name="Temporary Demo Router",
                    device_type="router",
                    ip_address="192.168.10.90",
                    status="online",
                )
                session.add(device)
                session.commit()
                print(f"CREATE: inserted {device.device_id} into the temporary database.")

                device = session.scalar(
                    select(DeviceRow).where(DeviceRow.device_id == "CRUD-DEMO-1")
                )
                if device is None:
                    raise RuntimeError("The sample device was not created")
                print(f"READ: retrieved {device.device_id} with status={device.status}.")

                device.status = "offline"
                session.commit()
                print(f"UPDATE: changed {device.device_id} to status={device.status}.")

                session.delete(device)
                session.commit()
                remaining_device = session.scalar(
                    select(DeviceRow).where(DeviceRow.device_id == "CRUD-DEMO-1")
                )
                print(
                    "DELETE: removed the sample row from the temporary database; "
                    f"it remains={remaining_device is not None}."
                )
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()