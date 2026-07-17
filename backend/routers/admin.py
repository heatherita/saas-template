from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from dao.domains_db import get_domain_by_name, get_domain_id, get_users_by_domain_id
from dao.users_db import get_user_by_identifier
from utils.api_helper import assert_domain_admin, require_active_user, require_platform_admin, to_domain_out, to_user_out, to_user_out_domain
from models.db_models import Domain, User
from utils.db import get_session
from auth_providers.local_auth import LocalAuth 
import logging


# setup.py - domain + internal config

router = APIRouter()
logger = logging.getLogger(__name__)

auth_provider = LocalAuth()  # Later this could be GoogleAuth(), etc.


@router.get("/users/list/{domain_name}")
def get_users(domain_name: str, db: Session = Depends(get_session), user: User = Depends(require_active_user)):
    assert_domain_admin(user, domain_name)
    logger.info(f"getting users for {domain_name}")
    try:        
        domain_id = get_domain_id(db, domain_name)
        logger.info(f"found domain id {domain_id} for {domain_name}")
        user_orms = get_users_by_domain_id(db, domain_id)
        if not user_orms:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No users found for domain {domain_name}",
            )
        logger.info(f"users: {len(user_orms)}")
            
        # users = db.query(User).filter(User.domain_id == domain_id).all()
        return {
            "users": [
                to_user_out(u)
                for u in user_orms
            ]
        }
    except Exception as e:
        msg = f"error trying to get users for {domain_name} {e}"
        print(msg)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=msg,
        )
        
@router.get("/domains/list/{username}")
def get_domains(username: str, db: Session = Depends(get_session), user: User = Depends(require_platform_admin)):
    logger.info(f"getting domains for {username}")
    try:
        user = get_user_by_identifier(db, username)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User with identifier {username} not found",
            )
        domains = [dm.domain for dm in user.domain_memberships]
        return {
            "domains": [
                to_domain_out(d)
                for d in domains
            ]
        }
    except Exception as e:
        msg = f"error trying to get domains for {username} {e}"
        print(msg)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=msg,
        )
        
@router.get("/memberships/list/{username}")
def get_memberships(username: str, db: Session = Depends(get_session), user: User = Depends(require_active_user)):
    logger.info(f"getting memberships for {username}")
    try:
        user = get_user_by_identifier(db, username)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User with identifier {username} not found",
            )
        memberships = user.domain_memberships
        return {
            "memberships": [
                {
                    "domain": to_domain_out(m.domain),
                    "role": m.role.name if m.role else None
                }
                for m in memberships
            ]
        }
    except Exception as e:
        msg = f"error trying to get memberships for {username} {e}"
        print(msg)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=msg,
        )
        
@router.get("/user/detail/{identifier}")
def get_user_by_identifier_route(identifier: str, domain_name:str, db: Session = Depends(get_session), user: User = Depends(require_platform_admin)):
    logger.info(f"getting user by identifier {identifier}")
    
    try:
        user = get_user_by_identifier(db, identifier)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User with identifier {identifier} not found",
            )
        return to_user_out(user)
    except Exception as e:
        msg = f"error trying to get user by identifier {identifier} {e}"
        print(msg)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=msg,
        )
        
@router.get("/user/detail/{identifier}/{domain_name}")
def get_user_by_identifier_route(identifier: str, domain_name:str, db: Session = Depends(get_session), user: User = Depends(require_active_user)):
    assert_domain_admin(user, domain_name)
    logger.info(f"getting user by identifier {identifier}")
    
    try:
        user_orm = get_user_by_identifier(db, identifier)
        domain_id = get_domain_id(db, domain_name)
        user = to_user_out_domain(user_orm, domain_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User with identifier {identifier} not found",
            )
        return user
    except Exception as e:
        msg = f"error trying to get user by identifier {identifier} {e}"
        print(msg)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=msg,
        )
        
@router.get("/domain/detail/{domain_name}")
def get_domain(domain_name: str, db: Session = Depends(get_session), user: User = Depends(require_active_user)):
    assert_domain_admin(user, domain_name)
    logger.info(f"getting domain {domain_name}")
    try:
        domain = get_domain_by_name(db, domain_name)
        if not domain:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Domain {domain_name} not found",
            )
        return to_domain_out(domain)
    except Exception as e:
        msg = f"error trying to get domain {domain_name} {e}"
        print(msg)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=msg,
        )
    
@router.get("/domains/active")
def get_active_domains(db: Session = Depends(get_session), user: User = Depends(require_platform_admin)):
    logger.info(f"getting active domains")
    try:
        domains = db.query(Domain).filter(Domain.active == True).all()
        return {
            "domains": [
                to_domain_out(d)
                for d in domains
            ]
        }
    except Exception as e:
        msg = f"error trying to get active domains {e}"
        print(msg)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=msg,
            
        )
        
@router.get("/users/active")
def get_active_users(db: Session = Depends(get_session), user: User = Depends(require_platform_admin)):
    logger.info(f"getting active users")
    try:
        users = db.query(User).filter(User.is_active == True).all()
        return {
            "users": [
                to_user_out(u)
                for u in users
            ]
        }
    except Exception as e:
        msg = f"error trying to get active users {e}"
        print(msg)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=msg,
            
        )
        
