from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Identity, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from vimeo_backend.db.base import Base


class CatalogItem(Base):
    __abstract__ = True
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    name: Mapped[str] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Artist(CatalogItem):
    __tablename__ = "artists"


class Style(CatalogItem):
    __tablename__ = "styles"


class ClassType(CatalogItem):
    __tablename__ = "class_types"


class Branding(CatalogItem):
    __tablename__ = "brandings"
