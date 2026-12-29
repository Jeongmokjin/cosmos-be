import ssl
from collections.abc import Iterator

import certifi
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import settings

connect_args = {"connect_timeout": 10}
if settings.database_tls:
    connect_args["ssl"] = ssl.create_default_context(cafile=certifi.where())

# 서버리스에서는 인스턴스마다 연결을 가지므로 적게 유지하고, 유휴 연결은 DB가 끊기 전에 버린다.
engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    pool_pre_ping=True,
    pool_recycle=240,
    pool_size=3,
    max_overflow=7,
)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session
