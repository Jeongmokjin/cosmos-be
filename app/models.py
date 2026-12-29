from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.mysql import VARCHAR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class Planet(Base):
    __tablename__ = "planets"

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
