from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


_tables_ready = False


def init_db() -> None:
    # Called lazily because serverless runtimes don't always run ASGI lifespan events.
    global _tables_ready
    if not _tables_ready:
        Base.metadata.create_all(engine)
        _tables_ready = True


def get_db() -> Iterator[Session]:
    init_db()
    with SessionLocal() as db:
        yield db
