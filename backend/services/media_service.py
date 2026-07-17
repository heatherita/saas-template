import hashlib
import json
import logging
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import boto3
from fastapi import HTTPException, UploadFile
from pydantic import ValidationError
from sqlalchemy import or_
from sqlalchemy.orm import Session

from dao.domains_db import get_domain_by_name
from models.db_models import User
from models.helper_models import get_media_asset_key, get_media_stage_paths
from models.media_models import MediaAsset, MediaModerationStatus
from models.media_schema import (
    ImageTechnicalMetadata,
    UnknownTechnicalMetadata,
    VideoTechnicalMetadata,
    normalize_media_technical_metadata,
    normalize_media_user_metadata,
)
from services.domain_service import av_scan_stream
from utils.media_policy import MediaPolicyError, validate_media_file_policy
from utils.settings import AV_ENABLED, AWS_REGION, MEDIA_VIDEO_MAX_BYTES, S3_NAME

logger = logging.getLogger(__name__)

s3_client = boto3.client("s3")
s3_presign_client = boto3.client("s3", region_name=AWS_REGION)


def sanitize_media_filename(name: str) -> str:
    base = re.sub(r"[^\w.\- ]", "_", name or "").strip().lstrip(".")
    return base[:160] or "media"


def media_asset_to_dict(asset: MediaAsset) -> dict:
    return {
        "asset_id": asset.asset_id,
        "domain_id": asset.domain_id,
        "domain_name": asset.domain.name if asset.domain else None,
        "source_key": asset.source_key,
        "original_filename": asset.original_filename,
        "current_filename": asset.current_filename,
        "mime": asset.mime,
        "size_bytes": asset.size_bytes,
        "sha256": asset.sha256,
        "width": asset.width,
        "height": asset.height,
        "duration_ms": asset.duration_ms,
        "title": asset.title,
        "alt_text": asset.alt_text,
        "description": asset.description,
        "tags": asset.tags,
        "metadata_json": asset.metadata_json,
        "technical_metadata_json": asset.technical_metadata_json,
        "moderation_status": asset.moderation_status.value
        if isinstance(asset.moderation_status, MediaModerationStatus)
        else asset.moderation_status,
        "is_enabled": asset.is_enabled,
        "created_at": asset.created_at.isoformat() if asset.created_at else None,
        "updated_at": asset.updated_at.isoformat() if asset.updated_at else None,
        "deleted_at": asset.deleted_at.isoformat() if asset.deleted_at else None,
    }


def get_media_asset(db: Session, *, domain_name: str, asset_id: str) -> MediaAsset:
    domain = get_domain_by_name(db, domain_name)
    if not domain:
        raise HTTPException(status_code=404, detail="Domain not found")

    asset = (
        db.query(MediaAsset)
        .filter(
            MediaAsset.domain_id == domain.id,
            MediaAsset.asset_id == asset_id,
            MediaAsset.deleted_at.is_(None),
        )
        .first()
    )
    if not asset:
        raise HTTPException(status_code=404, detail="Media asset not found")
    return asset


def list_media_assets(db: Session, *, domain_name: str) -> list[MediaAsset]:
    domain = get_domain_by_name(db, domain_name)
    if not domain:
        raise HTTPException(status_code=404, detail="Domain not found")

    return (
        db.query(MediaAsset)
        .filter(MediaAsset.domain_id == domain.id, MediaAsset.deleted_at.is_(None))
        .order_by(MediaAsset.created_at.desc())
        .all()
    )


def list_media_assets_all(db: Session) -> list[MediaAsset]:
    return (
        db.query(MediaAsset)
        .filter(MediaAsset.deleted_at.is_(None))
        .order_by(MediaAsset.created_at.desc())
        .all()
    )


def list_public_media_assets(db: Session, *, domain_name: str) -> list[MediaAsset]:
    domain = get_domain_by_name(db, domain_name)
    if not domain:
        raise HTTPException(status_code=404, detail="Domain not found")

    return (
        db.query(MediaAsset)
        .filter(
            MediaAsset.domain_id == domain.id,
            MediaAsset.deleted_at.is_(None),
            MediaAsset.is_enabled.is_(True),
            MediaAsset.moderation_status == MediaModerationStatus.approved,
        )
        .order_by(MediaAsset.created_at.desc())
        .all()
    )


def list_public_media_assets_all(db: Session) -> list[MediaAsset]:
    return (
        db.query(MediaAsset)
        .filter(
            MediaAsset.deleted_at.is_(None),
            MediaAsset.is_enabled.is_(True),
            MediaAsset.moderation_status == MediaModerationStatus.approved,
            or_(
                MediaAsset.mime.like("image/%"),
                MediaAsset.mime.like("video/%"),
            ),
        )
        .order_by(MediaAsset.created_at.desc())
        .all()
    )


def get_public_media_asset(db: Session, *, domain_name: str, asset_id: str) -> MediaAsset:
    domain = get_domain_by_name(db, domain_name)
    if not domain:
        raise HTTPException(status_code=404, detail="Domain not found")

    asset = (
        db.query(MediaAsset)
        .filter(
            MediaAsset.domain_id == domain.id,
            MediaAsset.asset_id == asset_id,
            MediaAsset.deleted_at.is_(None),
            MediaAsset.is_enabled.is_(True),
            MediaAsset.moderation_status == MediaModerationStatus.approved,
        )
        .first()
    )
    if not asset:
        raise HTTPException(status_code=404, detail="Media asset not found")
    return asset


def get_public_domain_preview_image_asset(db: Session, *, domain_name: str) -> MediaAsset | None:
    domain = get_domain_by_name(db, domain_name)
    if not domain:
        raise HTTPException(status_code=404, detail="Domain not found")

    base_filters = (
        MediaAsset.domain_id == domain.id,
        MediaAsset.deleted_at.is_(None),
        MediaAsset.is_enabled.is_(True),
        MediaAsset.moderation_status == MediaModerationStatus.approved,
        MediaAsset.mime.like("image/%"),
    )

    if domain.preview_media_asset_id:
        selected_asset = (
            db.query(MediaAsset)
            .filter(*base_filters, MediaAsset.asset_id == domain.preview_media_asset_id)
            .first()
        )
        if selected_asset:
            return selected_asset

    return (
        db.query(MediaAsset)
        .filter(*base_filters)
        .order_by(MediaAsset.created_at.desc())
        .first()
    )


async def stage_media_upload(domain_id: int, asset_id: str, file: UploadFile) -> tuple[Path, int, str]:
    safe_filename = sanitize_media_filename(file.filename or "media")
    stage_paths = get_media_stage_paths(domain_id, asset_id)
    if not stage_paths.asset:
        raise RuntimeError("Media asset staging path could not be resolved")
    stage_paths.asset.mkdir(parents=True, exist_ok=True)
    tmp_path = stage_paths.asset / safe_filename

    hasher = hashlib.sha256()
    bytes_written = 0
    try:
        await file.seek(0)
        with open(tmp_path, "wb") as out:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                bytes_written += len(chunk)
                if bytes_written > MEDIA_VIDEO_MAX_BYTES:
                    raise HTTPException(status_code=413, detail=f"{safe_filename} too large")
                hasher.update(chunk)
                out.write(chunk)

        if bytes_written == 0:
            raise HTTPException(status_code=400, detail="Empty upload")

        return tmp_path, bytes_written, hasher.hexdigest()
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def extract_image_metadata(path: Path) -> dict:
    from PIL import Image

    try:
        with Image.open(path) as image:
            return ImageTechnicalMetadata(
                width=int(image.width),
                height=int(image.height),
                format=image.format,
                mode=image.mode,
                is_animated=bool(getattr(image, "is_animated", False)),
                frame_count=int(getattr(image, "n_frames", 1)),
            ).model_dump(exclude_none=True)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Unable to inspect image metadata: {e}") from e


def extract_mp4_metadata(path: Path) -> dict:
    try:
        proc = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                str(path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail="ffprobe is not available") from e
    if proc.returncode != 0:
        raise HTTPException(status_code=400, detail=f"Unable to inspect video metadata: {proc.stderr.strip()}")

    payload = json.loads(proc.stdout or "{}")
    video_stream = next((s for s in payload.get("streams", []) if s.get("codec_type") == "video"), None)
    if not video_stream:
        raise HTTPException(status_code=400, detail="MP4 file has no video stream")

    duration = payload.get("format", {}).get("duration") or video_stream.get("duration")
    duration_ms = int(float(duration) * 1000) if duration else None
    return VideoTechnicalMetadata(
        width=int(video_stream["width"]) if video_stream.get("width") is not None else None,
        height=int(video_stream["height"]) if video_stream.get("height") is not None else None,
        duration_ms=duration_ms,
        format_name=payload.get("format", {}).get("format_name"),
        codec_name=video_stream.get("codec_name"),
        avg_frame_rate=video_stream.get("avg_frame_rate"),
    ).model_dump(exclude_none=True)


def extract_media_technical_metadata(path: Path, mime: str) -> dict:
    if mime.startswith("image/"):
        return extract_image_metadata(path)
    if mime == "video/mp4":
        return extract_mp4_metadata(path)
    return UnknownTechnicalMetadata().model_dump()


async def create_media_asset(
    db: Session,
    *,
    domain_name: str,
    file: UploadFile,
    user: User,
    title: str | None = None,
    alt_text: str | None = None,
    description: str | None = None,
) -> MediaAsset:
    domain = get_domain_by_name(db, domain_name)
    if not domain:
        raise HTTPException(status_code=404, detail="Domain not found")

    asset_id = f"asset_{uuid4().hex}"
    tmp_path, size_bytes, sha256 = await stage_media_upload(domain.id, asset_id, file)

    try:
        try:
            mime = validate_media_file_policy(tmp_path, filename=file.filename, size_bytes=size_bytes)
        except MediaPolicyError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e

        if AV_ENABLED:
            av_scan_stream(str(tmp_path))

        technical_metadata = normalize_media_technical_metadata(extract_media_technical_metadata(tmp_path, mime))

        current_filename = sanitize_media_filename(file.filename or tmp_path.name)
        source_key = str(get_media_asset_key(domain.id, asset_id, current_filename))

        s3_client.put_object(
            Bucket=S3_NAME,
            Key=source_key,
            Body=tmp_path.read_bytes(),
            ContentType=mime,
            Metadata={"sha256": sha256, "asset_id": asset_id, "domain_id": str(domain.id)},
        )

        asset = MediaAsset(
            asset_id=asset_id,
            domain_id=domain.id,
            source_key=source_key,
            original_filename=file.filename or current_filename,
            current_filename=current_filename,
            mime=mime,
            size_bytes=size_bytes,
            sha256=sha256,
            width=technical_metadata.get("width"),
            height=technical_metadata.get("height"),
            duration_ms=technical_metadata.get("duration_ms"),
            title=title,
            alt_text=alt_text,
            description=description,
            technical_metadata_json=technical_metadata,
            moderation_status=MediaModerationStatus.pending,
            created_by_user_id=user.id,
            is_enabled=True,
        )
        db.add(asset)
        db.commit()
        db.refresh(asset)
        return asset
    finally:
        tmp_path.unlink(missing_ok=True)


def generate_media_url(db: Session, *, domain_name: str, asset_id: str) -> dict:
    asset = get_media_asset(db, domain_name=domain_name, asset_id=asset_id)
    return generate_media_url_for_asset(asset)


def generate_public_media_url(db: Session, *, domain_name: str, asset_id: str) -> dict:
    asset = get_public_media_asset(db, domain_name=domain_name, asset_id=asset_id)
    return generate_media_url_for_asset(asset)


def generate_media_url_for_asset(asset: MediaAsset) -> dict:
    url = s3_presign_client.generate_presigned_url(
        ClientMethod="get_object",
        Params={
            "Bucket": S3_NAME,
            "Key": asset.source_key,
        },
        ExpiresIn=300,
        HttpMethod="GET",
    )
    return {"url": url, "expiresAt": int(time.time()) + 300}


def update_media_asset(
    db: Session,
    *,
    domain_name: str,
    asset_id: str,
    patch: dict,
) -> MediaAsset:
    asset = get_media_asset(db, domain_name=domain_name, asset_id=asset_id)

    allowed_fields = {
        "title",
        "alt_text",
        "description",
        "tags",
        "metadata_json",
        "is_enabled",
    }
    for key, value in patch.items():
        if key not in allowed_fields:
            continue
        if key == "metadata_json":
            try:
                value = normalize_media_user_metadata(value)
            except ValidationError as e:
                raise HTTPException(status_code=400, detail=e.errors()) from e
        setattr(asset, key, value)

    db.commit()
    db.refresh(asset)
    return asset


def update_media_assets_moderation(
    db: Session,
    *,
    domain_name: str,
    asset_ids: list[str],
    moderation_status: MediaModerationStatus,
) -> list[MediaAsset]:
    domain = get_domain_by_name(db, domain_name)
    if not domain:
        raise HTTPException(status_code=404, detail="Domain not found")

    normalized_asset_ids = list(dict.fromkeys(asset_id for asset_id in asset_ids if asset_id))
    if not normalized_asset_ids:
        raise HTTPException(status_code=400, detail="asset_ids is required")

    assets = (
        db.query(MediaAsset)
        .filter(
            MediaAsset.domain_id == domain.id,
            MediaAsset.asset_id.in_(normalized_asset_ids),
            MediaAsset.deleted_at.is_(None),
        )
        .all()
    )
    assets_by_id = {asset.asset_id: asset for asset in assets}
    missing_asset_ids = [asset_id for asset_id in normalized_asset_ids if asset_id not in assets_by_id]
    if missing_asset_ids:
        raise HTTPException(
            status_code=404,
            detail={"message": "Media asset not found", "asset_ids": missing_asset_ids},
        )

    status_value = MediaModerationStatus(moderation_status)
    for asset in assets:
        asset.moderation_status = status_value

    db.commit()
    for asset in assets:
        db.refresh(asset)

    return [assets_by_id[asset_id] for asset_id in normalized_asset_ids]


def delete_media_asset(db: Session, *, domain_name: str, asset_id: str) -> dict:
    asset = get_media_asset(db, domain_name=domain_name, asset_id=asset_id)
    s3_client.delete_object(Bucket=S3_NAME, Key=asset.source_key)
    asset.is_enabled = False
    asset.deleted_at = datetime.now(timezone.utc)
    db.commit()
    return {"ok": True, "asset_id": asset_id}
