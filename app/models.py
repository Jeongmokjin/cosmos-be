from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.mysql import VARCHAR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

# TiDB는 자동 증가 번호를 수만 개씩 건너뛸 수 있다. 번호가 은하에서의 위치와 목록 순서를 정하므로
# 1씩 늘어나게 한다. MySQL에서는 단순한 주석으로 무시된다.
SEQUENTIAL_ID = {"mysql_engine": "InnoDB /*T![auto_id_cache] AUTO_ID_CACHE 1 */"}


class Planet(Base):
    __tablename__ = "planets"
    __table_args__ = SEQUENTIAL_ID

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(20))
    # 정규화는 애플리케이션이 끝낸 값이므로 DB는 바이트 그대로 비교한다.
    name_key: Mapped[str] = mapped_column(
        VARCHAR(20, charset="utf8mb4", collation="utf8mb4_bin"), unique=True
    )
    password_hash: Mapped[str] = mapped_column(String(255))
    tagline: Mapped[str] = mapped_column(String(80), default="")
    appearance: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
    sections: Mapped[list["Section"]] = relationship(
        cascade="all, delete-orphan", order_by="Section.position", passive_deletes=True
    )


class Section(Base):
    """자기소개 한 항목. 대륙(주제) 또는 지층(시간순 이력)으로 그려진다."""

    __tablename__ = "sections"

    id: Mapped[int] = mapped_column(primary_key=True)
    planet_id: Mapped[int] = mapped_column(ForeignKey("planets.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(10))
    position: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(40))
    period: Mapped[str] = mapped_column(String(40), default="")
    body: Mapped[str] = mapped_column(Text)
    link: Mapped[str] = mapped_column(String(300), default="")


class UnlockAttempt(Base):
    """(행성, 접속자)별 비밀번호 시도 횟수. 서버가 여러 대여도 함께 세도록 DB에 둔다."""

    __tablename__ = "unlock_attempts"

    planet_id: Mapped[int] = mapped_column(
        ForeignKey("planets.id", ondelete="CASCADE"), primary_key=True, autoincrement=False
    )
    client: Mapped[str] = mapped_column(String(64), primary_key=True)
    count: Mapped[int] = mapped_column(Integer)
    window_start: Mapped[datetime] = mapped_column(DateTime, index=True)
