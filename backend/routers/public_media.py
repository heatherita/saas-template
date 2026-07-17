import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from dao.domains_db import get_domain_by_name
from services.media_service import (
    generate_media_url_for_asset,
    generate_public_media_url,
    get_public_domain_preview_image_asset,
    list_public_media_assets,
    list_public_media_assets_all,
    media_asset_to_dict,
)
from utils.db import get_session
from utils.settings import PUBLIC_BASE_URL


router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/domain/{domain_name}")
def get_public_domain(domain_name: str, db: Session = Depends(get_session)):
    domain = get_domain_by_name(db, domain_name)
    if not domain:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Domain not found")
    return {
        "name": domain.name,
        "fullname": domain.fullname,
        "url": domain.url,
        "preview_media_asset_id": domain.preview_media_asset_id,
    }


@router.get("/domain/{domain_name}/preview-image")
def get_public_domain_preview_image(
    domain_name: str,
    request: Request,
    db: Session = Depends(get_session),
):
    try:
        asset = get_public_domain_preview_image_asset(db, domain_name=domain_name)
        if not asset:
            base_url = PUBLIC_BASE_URL.rstrip("/") or str(request.base_url).rstrip("/")
            return RedirectResponse(url=f"{base_url}/logo.png", status_code=status.HTTP_302_FOUND)

        media_url = generate_media_url_for_asset(asset)
        return RedirectResponse(url=media_url["url"], status_code=status.HTTP_302_FOUND)
    except HTTPException:
        raise
    except Exception as e:
        msg = f"error generating public domain preview image {domain_name} {e}"
        logger.error(msg)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=msg)


@router.get("/media")
def get_public_media_all(db: Session = Depends(get_session)):
    try:
        assets = list_public_media_assets_all(db)
    except Exception as e:
        msg = f"error finding public media {e}"
        logger.error(msg)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=msg)
    return {"ok": True, "assets": [media_asset_to_dict(asset) for asset in assets]}


@router.get("/media/{domain_name}")
def get_public_media(domain_name: str, db: Session = Depends(get_session)):
    try:
        assets = list_public_media_assets(db, domain_name=domain_name)
    except HTTPException:
        raise
    except Exception as e:
        msg = f"error finding public media for {domain_name} {e}"
        logger.error(msg)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=msg)
    return {"ok": True, "assets": [media_asset_to_dict(asset) for asset in assets]}


@router.get("/media/{domain_name}/{asset_id}/presigned")
def presign_public_media(domain_name: str, asset_id: str, db: Session = Depends(get_session)):
    try:
        return generate_public_media_url(db, domain_name=domain_name, asset_id=asset_id)
    except HTTPException:
        raise
    except Exception as e:
        msg = f"error generating public media url {domain_name} {asset_id} {e}"
        logger.error(msg)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=msg)
