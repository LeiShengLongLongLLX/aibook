from collections.abc import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

settings = get_settings()
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _rooms_schema_outdated() -> bool:
    """旧版 rooms 无 campus/equipment 时重建表（演示库可接受丢数据）。"""
    from sqlalchemy import inspect

    insp = inspect(engine)
    if "rooms" not in insp.get_table_names():
        return False
    cols = {c["name"] for c in insp.get_columns("rooms")}
    return "campus" not in cols or "equipment" not in cols


def _ensure_room_columns() -> None:
    from sqlalchemy import inspect

    insp = inspect(engine)
    if "rooms" not in insp.get_table_names():
        return
    cols = {c["name"] for c in insp.get_columns("rooms")}
    if "image_path" in cols:
        return
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE rooms ADD COLUMN image_path VARCHAR(255)"))


def _ensure_user_columns() -> None:
    from sqlalchemy import inspect

    insp = inspect(engine)
    if "users" not in insp.get_table_names():
        return
    cols = {c["name"] for c in insp.get_columns("users")}
    statements = []
    if "avatar_path" not in cols:
        statements.append("ALTER TABLE users ADD COLUMN avatar_path VARCHAR(255)")
    if "phone" not in cols:
        statements.append("ALTER TABLE users ADD COLUMN phone VARCHAR(32)")
    if "email" not in cols:
        statements.append("ALTER TABLE users ADD COLUMN email VARCHAR(128)")
    if not statements:
        return
    with engine.begin() as conn:
        for statement in statements:
            conn.execute(text(statement))


def init_db() -> None:
    from app import models  # noqa: F401

    if settings.database_url.startswith("postgresql"):
        with engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS btree_gist"))

    if _rooms_schema_outdated():
        from app.models import Booking, Room

        Base.metadata.drop_all(bind=engine, tables=[Booking.__table__, Room.__table__])

    Base.metadata.create_all(bind=engine)
    _ensure_room_columns()
    _ensure_user_columns()

    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO user_registrations (user_id, employee_no, name, created_at, source)
            SELECT id, employee_no, name, created_at, 'existing'
            FROM users
            WHERE NOT EXISTS (
                SELECT 1 FROM user_registrations WHERE user_registrations.user_id = users.id
            )
            ON CONFLICT (user_id) DO NOTHING
        """))

    if settings.database_url.startswith("postgresql"):
        with engine.begin() as conn:
            conn.execute(
                text(
                    """
                    DO $$
                    BEGIN
                        IF NOT EXISTS (
                            SELECT 1 FROM pg_constraint WHERE conname = 'booking_no_overlap'
                        ) THEN
                            ALTER TABLE bookings
                            ADD CONSTRAINT booking_no_overlap
                            EXCLUDE USING gist (
                                room_id WITH =,
                                tstzrange(start_at, end_at, '[)') WITH &&
                            )
                            WHERE (status = 'confirmed');
                        END IF;
                    END $$;
                    """
                )
            )


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record) -> None:  # noqa: ANN001, ARG001
    if settings.database_url.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
