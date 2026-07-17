import json
import shutil

from fastapi import APIRouter, Depends, HTTPException, status, Body, UploadFile, File, Form
from sqlalchemy.orm import Session
from dao.domains_db import get_domain_id
from dao.users_db import get_user_by_identifier, get_user_by_status, get_user_id, remove_user_membership, update_pending_user
from utils.api_helper import assert_domain_admin, require_active_user, require_platform_admin, to_user_out
from models.db_models import Domain, User
from models.base import (
    DomainCreateRequest,
    DomainMembershipOut,
    DomainPreviewMediaUpdate,
    RegisterIn,
    StatusEnum,
    UserOut,
    UserUpdateRequest,
)
from models.helper_models import get_stage_paths
from models.media_models import MediaAsset, MediaModerationStatus
from utils.db import get_session
from services.data_service import create_domain_db, create_user_db_with_domain, create_users_db
from services.domain_service import create_domain_fs, ensure_domain_dirs, upload_prompt
from routers.auth import get_user
from auth_providers.local_auth import LocalAuth 
from utils.settings import ADMIN_EMAIL, DEFAULT_PROMPT_PLACEHOLDER
import logging


# setup.py - domain + internal config

router = APIRouter()
logger = logging.getLogger(__name__)

auth_provider = LocalAuth()  # Later this could be GoogleAuth(), etc.


@router.post("/create/domain")
def add_setup_data(d:DomainCreateRequest, db: Session = Depends(get_session), user: User = Depends(require_platform_admin)):
    try:
        prompt_str = d.prompt
        if not prompt_str:
            prompt_str = DEFAULT_PROMPT_PLACEHOLDER
        domain_config = d.domain_config
        domain_name = domain_config.domain_name
        logger.info(f"calling create_domain_db for {domain_name}")
        # users_json = ((d.json_config or {}).get("users") or {})
        # domain_json = ((d.json_config or {}).get("domain") or {})
        create_domain_db(domain_name, d.domain_config, current_user_is_admin=True, db=db)
        if d.users_config:
            create_users_db(d.users_config, domain_name, current_user_is_admin=True, db=db)
        logger.info(f"calling create_domain_fs for {domain_name}")
        create_domain_fs(domain_config.domain_name, prompt_str)        
    except Exception as e:
        msg = f"error trying to setup {domain_name} {e}"
        print(msg)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=msg,
        )
    return  {"ok": True, "message": f"domain {domain_config.domain_name} created. Please upload documents and prompt"}

@router.post("/create/user")
def add_user_data(p: RegisterIn, db: Session = Depends(get_session), user: User = Depends(require_platform_admin)):
    try:
        # user_json = ((d.json_config or {}).get("user") or {})
        logger.info(f"calling create_user_db with {p.username}")
        user = create_user_db_with_domain(p.domain_name, p, current_user_is_admin=True, db=db)
        logger.info(f"calling create_user_db")
    except Exception as e:
        msg = f"error trying to setup {p.username} {p.domain_name} {e}"
        print(msg)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=msg,
        )
    logger.info(f"user {p.username} created in {p.domain_name}. Please upload documents and prompt")
    return user

@router.get("/update/dirs/{domain_name}")
def update_dirs(domain_name: str, user: User = Depends(require_platform_admin)):
    logger.info(f"updating directories for {domain_name}")
    try:
        ensure_domain_dirs(domain_name)
    except Exception as e:
        msg = f"error trying to update directories for {domain_name} {e}"
        print(msg)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=msg,
        )
    return {"ok": True, "message": f"domain {domain_name} directories ensured."}



@router.post("/update/prompt")
async def update_prompt(domain_name: str = Form(...),  prompt: UploadFile = File(...), user: User = Depends(require_active_user)):
    assert_domain_admin(user, domain_name)
    logger.info(f"updating prompt for {domain_name} and file: {prompt.filename}")
    try:
        ensure_domain_dirs(domain_name)
        stage_paths = get_stage_paths(domain_name)     
        prompt_file = stage_paths.prompt_file
        prompt_result = await upload_prompt(domain_name, prompt_file, prompt)
        logger.info(f"upload domain prompt: {prompt_result}")
    except Exception as e:
        msg = f"error trying to update domain prompt for {domain_name} {e}"
        print(msg)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=msg,
        )
    return None


@router.patch("/domain/{domain_name}/preview-media")
def update_domain_preview_media(
    domain_name: str,
    payload: DomainPreviewMediaUpdate,
    db: Session = Depends(get_session),
    user: User = Depends(require_active_user),
):
    assert_domain_admin(user, domain_name)
    asset_id = payload.asset_id.strip()
    if not asset_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="asset_id is required")

    domain = db.query(Domain).filter(Domain.name == domain_name).first()
    if not domain:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Domain not found")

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
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media asset not found")

    if not asset.is_enabled:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Preview media must be enabled")

    if asset.moderation_status != MediaModerationStatus.approved:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Preview media must be approved")

    if not asset.mime.startswith("image/"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Preview media must be an image")

    domain.preview_media_asset_id = asset.asset_id
    db.commit()
    db.refresh(domain)
    return {"ok": True, "domain_name": domain.name, "preview_media_asset_id": domain.preview_media_asset_id}


@router.post("/remove/member")
def remove_membership(u: UserUpdateRequest= Body(...), db: Session = Depends(get_session), user: User = Depends(require_platform_admin)):
    logger.info(f"removing membership for {u.identifier} in domain {u.domain_name}")
    user_id = get_user_id(db, username=u.identifier)
    domain_id = get_domain_id(db, domain_name=u.domain_name)
    updated = remove_user_membership(db, user_id, domain_id)        
    # logger.info(f"updated user is {updated}")
    return to_user_out(updated)



@router.post("/update/user")
def update_user(u: UserUpdateRequest = Body(...), db: Session = Depends(get_session), user: User = Depends(require_platform_admin)):
    # target_id = u.id
    new_status = u.status
    logger.info(f"status is {new_status} and has type {type(new_status)}. Active user is {user.username} id {user.id}")
    if new_status is not None:
        user_id = get_user_id(db, username=u.identifier)
        domain_id = get_domain_id(db, domain_name=u.domain_name)
        updated = update_pending_user(db, user_id, domain_id, u.role_name, new_status)
        # logger.info(f"updated user is {updated}")
        return to_user_out(updated)
    raise HTTPException(status_code=401, detail="Invalid status")

@router.get("/pending/user")
def get_pending(db: Session = Depends(get_session), user: User = Depends(require_platform_admin)):
    """Return domains/users flagged for manual review."""
    users = get_user_by_status(db, StatusEnum.pending)          # e.g., pending_review == True
    return {
        "users": [
        to_user_out(updated)
            for updated in users
        ]
    }
    
@router.delete("/delete/user")
def delete_user_data(identifier: str, db: Session = Depends(get_session), user: User = Depends(require_platform_admin)):
    try:
        logger.info(f"User {user.username} deleting {identifier} in database")

        user_to_delete = get_user_by_identifier(db, identifier)
        if user_to_delete:
            db.delete(user_to_delete)
            db.commit()
        else:
            logger.info(f"delete_user_data: user {identifier} not found in database.")
    except Exception as e:
        logger.info(f"caught exception deleting user {e}")
    return {};

@router.delete("/delete/domain")
def delete_domain_data(domain_name:str, db: Session = Depends(get_session), user: User = Depends(require_platform_admin)):
    logger.info(f"User {user.username} deleting {domain_name} and users in database")
    
    try:

        domain = db.query(Domain).filter(Domain.name==domain_name).first()
        if domain:
            db.delete(domain)
            db.commit()            
        else:
            logger.info(f"delete_domain_data: domain {domain_name} not found in database.")
        staging_paths = get_stage_paths(domain_name)
        logger.info(f"deleting stage dir: {staging_paths.domain}")
        shutil.rmtree(str(staging_paths.domain), ignore_errors=False)
        
    except FileNotFoundError:
        logger.warning(f"The directory {str(staging_paths.domain)} does not exist.")
    except Exception as e:
        logger.error(f"An error occurred: {e}")
        raise HTTPException(status_code=401, detail="Unable to delete domain. Are there still active users in the domain?")
    return {};
