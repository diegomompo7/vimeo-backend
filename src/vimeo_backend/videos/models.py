from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Identity,
    Integer,
    Text,
    func,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column

from vimeo_backend.db.base import Base


class Video(Base):
    __tablename__ = "videos"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)
    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id", ondelete="RESTRICT"), index=True)
    style_id: Mapped[int] = mapped_column(ForeignKey("styles.id", ondelete="RESTRICT"), index=True)
    class_type_id: Mapped[int] = mapped_column(ForeignKey("class_types.id", ondelete="RESTRICT"), index=True)
    branding_id: Mapped[int] = mapped_column(ForeignKey("brandings.id", ondelete="RESTRICT"), index=True)
    provider: Mapped[str] = mapped_column(Text)
    provider_upload_id: Mapped[str | None] = mapped_column(Text, unique=True)
    provider_video_id: Mapped[str | None] = mapped_column(Text, unique=True)
    playback_id: Mapped[str | None] = mapped_column(Text)
    thumbnail_url: Mapped[str | None] = mapped_column(Text)
    is_published: Mapped[bool] = mapped_column(server_default=true())
    status: Mapped[str] = mapped_column(Text, server_default="uploading")
    duration_seconds: Mapped[int | None] = mapped_column(Integer)
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
