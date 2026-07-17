from utils.settings import ACCESS_COOKIE, ADMIN_EMAIL, ALLOWED_DOMAIN_ROLES, DEFAULT_SELF_ROLE, PLATFORM_ADMIN_OVERRIDE
from fastapi import Depends, Request, HTTPException, Body, status, Form
from sqlalchemy.orm import Session
from models.db_models import Domain, DomainMembers, User
from models.base import DomainMembershipOut, DomainOut, DomainRole, StatusEnum, UserOut, UserOutDomain
from utils.db import get_session
from auth_providers.local_auth import LocalAuth, oauth2_scheme
from dateutil import parser
from datetime import date, datetime
import os
import logging

logger = logging.getLogger(__name__)
auth_provider = LocalAuth()  # Later this could be GoogleAuth(), etc.

#DEPRECATEd: use utils.settings.PLATFORM_ADMIN_OVERRIDE
def env_bool(name: str, default: bool = False) -> bool:
    v = os.getenv(name)
    if v is None:
        return default
    return v.strip().lower() in {"1", "true", "t", "yes", "y", "on"}

def access_token_from_cookie(request: Request) -> str:
    token = request.cookies.get(ACCESS_COOKIE)
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return token


#Deprecate
def parse_loose_date(value: str) -> date | None:
    if not value or not value.strip():
        return None

    try:
        dt = parser.parse(value, fuzzy=True, default=None)
        return dt.date()
    except Exception:
        return None

def require_active_user(token: str = Depends(access_token_from_cookie),db: Session = Depends(get_session)) -> User:
    """Reject disabled accounts before proceeding."""
    logger.info(f"req active user")
    user = auth_provider.get_user(token, db)
    logger.info(f"active user is {user.username} with status {user.status}")
    if not user:
        # logger.info(f"invalid token: {token}")
        raise HTTPException(status_code=401, detail="Invalid token")
    # if user.status == "disabled":
    if user.status == StatusEnum.disabled.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account disabled. Please contact support.",
        )
    return user

def require_platform_admin(user: User = Depends(require_active_user)) -> User:
    if not getattr(user, "is_platform_admin", False):
        raise HTTPException(status_code=403, detail="Platform admin required")
    return user



def assert_domain_member(user: User, domain_name: str) -> None:
    logger.info(f"assert_domain_member for {user.username} in {domain_name} and is_platform_admin {user.is_platform_admin} and override is {PLATFORM_ADMIN_OVERRIDE}")
    if user.is_platform_admin: 
        if PLATFORM_ADMIN_OVERRIDE:
            return
        else:
            raise HTTPException(403, "Platform admin cannot access tenant domains (admin-blind)")

    else:
        dm = user.get_domain_membership(domain_name)
        logger.info(f"assert_domain_member for {user.username} in {domain_name}, dm is {dm}")
        if not dm or dm.role.name not in [DomainRole.domain_member.value,
                                          DomainRole.domain_admin.value]:
            raise HTTPException(403, "Domain member required")
    return


def assert_domain_admin(user: User, domain_name: str) -> None:
    logger.info(f"assert_domain_admin for {user.username} in {domain_name} and is_platform_admin {user.is_platform_admin} and override is {PLATFORM_ADMIN_OVERRIDE}")   
    if user.is_platform_admin:
        if PLATFORM_ADMIN_OVERRIDE:
            return
        else:
            raise HTTPException(403, "Platform admin cannot access tenant domains (admin-blind)")
    else:
        dm = user.get_domain_membership(domain_name)
        logger.info(f"assert_domain_admin for {user.username} in {domain_name}, dm is {dm} role is {dm.role.name} compare to {DomainRole.domain_admin.value} is {dm.role.name == DomainRole.domain_admin.value}")
        if not dm:
            raise HTTPException(403, "role missing")
        else:
            if dm.role.name != DomainRole.domain_admin.value:
                raise HTTPException(403, "Domain admin required")
    return
   
def to_domain_out(domain_orm) -> DomainOut:
    return DomainOut.model_validate(domain_orm)

def to_domain_membership_out(dm_orm:DomainMembers) -> DomainMembershipOut:
    return DomainMembershipOut(
        domain_id=dm_orm.domain_id,
        role_name=dm_orm.role_name,  # DomainRole enum will validate
        domain=to_domain_out(dm_orm.domain),
    )    
        
def to_user_out(user_orm:User) -> UserOut:
    return UserOut(
        id=user_orm.id,
        username=user_orm.username,
        email=user_orm.email,
        fullname=user_orm.fullname,
        status=user_orm.status,
        date_created=user_orm.date_created,
        mfa_enabled=user_orm.mfa_enabled,
        is_platform_admin=getattr(user_orm, "is_platform_admin", False),
        domains=[
            to_domain_membership_out(dm)
            for dm in (user_orm.domain_memberships or [])
        ],
    )
    
def to_user_out_domain(user_orm:User, domain_id) -> UserOutDomain:
    domain_membership = None
    for dm in (user_orm.domain_memberships or []):
        logger.info(f"checking domain membership for {user_orm.username} in {dm} with type {type(dm)} and domain_id {dm.domain_id} against {domain_id}")
    for dm in (user_orm.domain_memberships or []):
        if dm.domain_id == domain_id:
            domain_membership = dm
            break
    logger.info(f"domain membership found: {domain_membership}")
    if not domain_membership:
        raise ValueError(f"User {user_orm.username} is not a member of domain {domain_id}")
    return UserOutDomain(
        id=user_orm.id,
        username=user_orm.username,
        email=user_orm.email,
        fullname=user_orm.fullname,
        status=user_orm.status,
        date_created=user_orm.date_created,
        mfa_enabled=user_orm.mfa_enabled,
        is_platform_admin=getattr(user_orm, "is_platform_admin", False),
        domains=[
            to_domain_membership_out(domain_membership)
        ],
    )
    
    
def resolve_registration_role_name(
    requested_role: str | None,
    is_admin: bool,
) -> str:
    if not requested_role:
        return DEFAULT_SELF_ROLE

    if requested_role not in ALLOWED_DOMAIN_ROLES:
        return DEFAULT_SELF_ROLE  # or raise 400 if you prefer

    if is_admin:
        return requested_role

    return DEFAULT_SELF_ROLE



    





            
