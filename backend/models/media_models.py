from enum import Enum

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from utils.db import Base


class MediaModerationStatus(str, Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


class MediaAssetEventType(str, Enum):
    uploaded = "uploaded"
    updated = "updated"
    approved = "approved"
    rejected = "rejected"
    deleted = "deleted"
    restored = "restored"
    replaced = "replaced"


class MediaAsset(Base):
    __tablename__ = "media_assets"

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(String(80), nullable=False)
    domain_id = Column(Integer, ForeignKey("domains.id", ondelete="CASCADE"), nullable=False)
    source_key = Column(String, nullable=False, unique=True)
    original_filename = Column(String, nullable=False)
    current_filename = Column(String, nullable=False)
    mime = Column(String(128), nullable=False)
    size_bytes = Column(BigInteger, nullable=False)
    sha256 = Column(String(64), nullable=False)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    title = Column(String, nullable=True)
    alt_text = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    tags = Column(JSONB, nullable=True)
    metadata_json = Column(JSONB, nullable=True)
    technical_metadata_json = Column(JSONB, nullable=True)
    moderation_status = Column(
        SAEnum(
            MediaModerationStatus,
            name="media_moderation_status_enum",
            validate_strings=True,
        ),
        nullable=False,
        default=MediaModerationStatus.pending,
        server_default=MediaModerationStatus.pending.value,
    )
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    is_enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    domain = relationship("Domain", lazy="selectin")
    created_by = relationship("User", lazy="selectin")

    __table_args__ = (
        UniqueConstraint("domain_id", "asset_id", name="uq_media_assets_domain_asset_id"),
        Index("ix_media_assets_domain_created_at", "domain_id", "created_at"),
        Index("ix_media_assets_domain_moderation", "domain_id", "moderation_status"),
    )


class MediaAssetEvent(Base):
    __tablename__ = "media_asset_events"

    id = Column(Integer, primary_key=True, index=True)
    media_asset_id = Column(Integer, ForeignKey("media_assets.id", ondelete="CASCADE"), nullable=False)
    asset_id = Column(String(80), nullable=False)
    domain_id = Column(Integer, ForeignKey("domains.id", ondelete="CASCADE"), nullable=False)
    event_type = Column(
        SAEnum(
            MediaAssetEventType,
            name="media_asset_event_type_enum",
            validate_strings=True,
        ),
        nullable=False,
    )
    actor_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    metadata_json = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    media_asset = relationship("MediaAsset", lazy="selectin")
    domain = relationship("Domain", lazy="selectin")
    actor = relationship("User", lazy="selectin")

    __table_args__ = (
        Index("ix_media_asset_events_asset_created_at", "media_asset_id", "created_at"),
        Index("ix_media_asset_events_domain_created_at", "domain_id", "created_at"),
        Index("ix_media_asset_events_asset_id", "asset_id"),
    )
