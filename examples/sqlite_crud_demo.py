from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import DeviceRow


def main() -> None:
    with TemporaryDirectory() as temporary_directory:
        database_path = Path(temporary_directory) / "crud-demo.db"
        engine = create_engine(
            f"sqlite:///{database_path}",
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(bind=engine)
        SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

        with SessionLocal() as session:
            device = DeviceRow(
                device_id="DEMO-DELETE",
                name="CRUD Demo Device",
                device_type="server",
                ip_address="192.0.2.50",
                status="online",
            )
            session.add(device)
            session.commit()
            print("Create: inserted DEMO-DELETE")

            device = session.scalar(
                select(DeviceRow).where(DeviceRow.device_id == "DEMO-DELETE")
            )
            print(f"Read: found {device.device_id}")

            device.status = "offline"
            session.commit()
            print(f"Update: changed status to {device.status}")

            session.delete(device)
            session.commit()
            print("Delete: removed DEMO-DELETE with session.delete()")

        engine.dispose()


if __name__ == "__main__":
    main()