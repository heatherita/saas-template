import logging

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from models.db_models import User
from models.media_models import MediaModerationStatus
from models.media_schema import MediaUserMetadata
from services.media_service import (
    create_media_asset,
    delete_media_asset,
    generate_media_url,
    list_media_assets_all,
    list_media_assets,
    media_asset_to_dict,
    update_media_asset,
    update_media_assets_moderation,
)
from utils.api_helper import (
    assert_domain_admin,
    assert_domain_member,
    require_active_user,
    require_platform_admin,
)
from utils.db import get_session
from utils.rate_limit import inject_user, rate_limiter

router = APIRouter()
logger = logging.getLogger(__name__)


class MediaAssetPatch(BaseModel):
    title: str | None = None
    alt_text: str | None = None
    description: str | None = None
    tags: list[str] | None = None
    metadata_json: MediaUserMetadata | None = None
    is_enabled: bool | None = None


class MediaModerationPatch(BaseModel):
    asset_ids: list[str]
    moderation_status: MediaModerationStatus


class MediaModerationStatusPatch(BaseModel):
    moderation_status: MediaModerationStatus


@router.post(
    "/upload",
    dependencies=[Depends(inject_user), Depends(rate_limiter(limit=12, window=60, scope="media_upload"))],
)
async def upload_media(
    domain_name: str = Form(...),
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    alt_text: str | None = Form(default=None),
    description: str | None = Form(default=None),
    user: User = Depends(require_active_user),
    db: Session = Depends(get_session),
):
    assert_domain_member(user, domain_name)
    asset = await create_media_asset(
        db,
        domain_name=domain_name,
        file=file,
        user=user,
        title=title,
        alt_text=alt_text,
        description=description,
    )
    return {"ok": True, "asset": media_asset_to_dict(asset)}


@router.get("/list/{domain_name}")
def list_media(
    domain_name: str,
    user: User = Depends(require_active_user),
    db: Session = Depends(get_session),
):
    assert_domain_member(user, domain_name)
    assets = list_media_assets(db, domain_name=domain_name)
    return {"ok": True, "assets": [media_asset_to_dict(asset) for asset in assets]}


@router.get("")
def list_media_platform_admin(
    user: User = Depends(require_platform_admin),
    db: Session = Depends(get_session),
):
    logger.info(f"platform admin listing all media assets")
    assets = list_media_assets_all(db)
    return {"ok": True, "assets": [media_asset_to_dict(asset) for asset in assets]}


@router.get("/platform-admin/{domain_name}/{asset_id}/presigned")
def presign_media_platform_admin(
    domain_name: str,
    asset_id: str,
    user: User = Depends(require_platform_admin),
    db: Session = Depends(get_session),
):
    return generate_media_url(db, domain_name=domain_name, asset_id=asset_id)


@router.get("/{domain_name}/{asset_id}/presigned")
def presign_media(
    domain_name: str,
    asset_id: str,
    user: User = Depends(require_active_user),
    db: Session = Depends(get_session),
):
    assert_domain_member(user, domain_name)
    return generate_media_url(db, domain_name=domain_name, asset_id=asset_id)


@router.patch("/moderate/{domain_name}")
def patch_media_moderation(
    domain_name: str,
    patch: MediaModerationPatch,
    user: User = Depends(require_platform_admin),
    db: Session = Depends(get_session),
):
    updated_assets = update_media_assets_moderation(
        db,
        domain_name=domain_name,
        asset_ids=patch.asset_ids,
        moderation_status=patch.moderation_status,
    )
    return {"ok": True, "assets": [media_asset_to_dict(asset) for asset in updated_assets]}


@router.patch("/moderate/{domain_name}/{asset_ids}")
def patch_media_moderation_path(
    domain_name: str,
    asset_ids: str,
    patch: MediaModerationStatusPatch,
    user: User = Depends(require_platform_admin),
    db: Session = Depends(get_session),
):
    updated_assets = update_media_assets_moderation(
        db,
        domain_name=domain_name,
        asset_ids=[asset_id.strip() for asset_id in asset_ids.split(",")],
        moderation_status=patch.moderation_status,
    )
    return {"ok": True, "assets": [media_asset_to_dict(asset) for asset in updated_assets]}


@router.patch("/{domain_name}/{asset_id}")
def patch_media(
    domain_name: str,
    asset_id: str,
    patch: MediaAssetPatch,
    user: User = Depends(require_active_user),
    db: Session = Depends(get_session),
):
    assert_domain_admin(user, domain_name)
    patch_data = patch.model_dump(exclude_unset=True)
    asset = update_media_asset(db, domain_name=domain_name, asset_id=asset_id, patch=patch_data)
    return {"ok": True, "asset": media_asset_to_dict(asset)}


@router.delete("/{domain_name}/{asset_id}")
def delete_media(
    domain_name: str,
    asset_id: str,
    user: User = Depends(require_active_user),
    db: Session = Depends(get_session),
):
    assert_domain_admin(user, domain_name)
    return delete_media_asset(db, domain_name=domain_name, asset_id=asset_id)
