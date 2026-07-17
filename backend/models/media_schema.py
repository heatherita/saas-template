from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class MediaUserMetadata(BaseModel):
    """User-editable metadata stored in media_assets.metadata_json."""

    model_config = ConfigDict(extra="forbid")

    source_url: str | None = Field(default=None, max_length=2048)
    credit: str | None = Field(default=None, max_length=512)
    license: str | None = Field(default=None, max_length=256)
    caption: str | None = Field(default=None, max_length=2048)
    generator: str | None = Field(default=None, max_length=256)
    model: str | None = Field(default=None, max_length=512)
    prompt: str | None = Field(default=None, max_length=12000)
    custom: dict[str, Any] | None = None


class ImageTechnicalMetadata(BaseModel):
    """Extracted image facts stored in media_assets.technical_metadata_json."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["image"] = "image"
    width: int | None = Field(default=None, ge=0)
    height: int | None = Field(default=None, ge=0)
    format: str | None = None
    mode: str | None = None
    is_animated: bool = False
    frame_count: int | None = Field(default=None, ge=0)


class VideoTechnicalMetadata(BaseModel):
    """Extracted MP4 facts stored in media_assets.technical_metadata_json."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["video"] = "video"
    width: int | None = Field(default=None, ge=0)
    height: int | None = Field(default=None, ge=0)
    duration_ms: int | None = Field(default=None, ge=0)
    format_name: str | None = None
    codec_name: str | None = None
    avg_frame_rate: str | None = None


class UnknownTechnicalMetadata(BaseModel):
    """Fallback for media types without a technical extractor."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["unknown"] = "unknown"


MediaTechnicalMetadata = ImageTechnicalMetadata | VideoTechnicalMetadata | UnknownTechnicalMetadata


def normalize_media_user_metadata(value: MediaUserMetadata | dict[str, Any] | None) -> dict[str, Any] | None:
    if value is None:
        return None
    if isinstance(value, MediaUserMetadata):
        return value.model_dump(exclude_none=True)
    return MediaUserMetadata.model_validate(value).model_dump(exclude_none=True)


def normalize_media_technical_metadata(value: MediaTechnicalMetadata | dict[str, Any]) -> dict[str, Any]:
    if isinstance(value, (ImageTechnicalMetadata, VideoTechnicalMetadata, UnknownTechnicalMetadata)):
        return value.model_dump(exclude_none=True)

    kind = value.get("kind")
    if kind == "image":
        return ImageTechnicalMetadata.model_validate(value).model_dump(exclude_none=True)
    if kind == "video":
        return VideoTechnicalMetadata.model_validate(value).model_dump(exclude_none=True)
    return UnknownTechnicalMetadata.model_validate(value).model_dump(exclude_none=True)
