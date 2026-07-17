import json
import logging
from datetime import datetime
from enum import Enum

from dao.domains_db import get_domain_id
from models.base import StatusEnum
from models.db_models import Domain, DomainMembers, Role, User
from passlib.context import CryptContext
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session, selectinload
from utils.settings import ALLOWED_DOMAIN_ROLES

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
logger = logging.getLogger(__name__)


def normalize_role_name(role_name: str | Enum | None) -> str | None:
    if isinstance(role_name, Enum):
        return str(role_name.value)
    return role_name


def get_or_create_domain_role(db: Session, role_name: str | Enum | None) -> Role:
    normalized_role_name = normalize_role_name(role_name)
    if normalized_role_name not in ALLOWED_DOMAIN_ROLES:
        raise RuntimeError(f"Unknown role: {normalized_role_name}")

    role = db.query(Role).filter_by(name=normalized_role_name).first()
    if role:
        return role

    role = Role(
        name=normalized_role_name,
        scope="domain",
        description=f"{normalized_role_name.replace('_', ' ')} role",
    )
    db.add(role)
    db.flush()
    return role

def get_user_by_identifier(db: Session, identifier: str):
    logger.info(f"searching for user with identifier {identifier}")
    return db.query(User).filter(or_(User.username == identifier, User.email == identifier)).first()

def get_user_by_username_or_email(db: Session, identifier: str, email: str):
    logger.info(f"searching for user with identifier {identifier} or email {email}")
    return db.query(User).filter(or_(User.username == identifier, User.email == email)).first()

def get_user_by_username(db: Session, username: str):
    return db.query(User).filter(User.username == username).first()

def get_user_by_status(db: Session, status: StatusEnum):
    logger.info(f"get_user_by_status with {status}")
    return db.query(User).filter(User.status == status).all()

def get_user_by_email(db: Session, email: str):
    logger.info(f"get_user_by_email with {email}")
    return db.query(User).filter(User.email == email).first()

def get_user_by_id(db: Session, uid: int):
    return db.query(User).filter(User.id == uid).first()

def get_user_id(db: Session, username: str):
    return db.query(User).filter(User.username == username).first().id

def get_user_membership(db: Session, user_id:int, domain_id:int):
    return db.query(DomainMembers).filter(and_(DomainMembers.user_id==user_id, DomainMembers.domain_id==domain_id)).first()

def remove_user_membership(db: Session, user_id:int, domain_id:int):
    
    logger.info(f"remove_user_domain user_id:{user_id} domain_id: {domain_id}")
    # db_user = db.query(User).filter(User.id == user_id).first()
    db_user = (
        db.query(User)
        .options(selectinload(User.domain_memberships).selectinload(DomainMembers.domain))
        .filter(User.id == user_id)
        .one()
    )
    # db_user.domain_memberships = [dm for dm in db_user.domain_memberships if dm.domain_id == domain_id]
    for mem in db_user.domain_memberships:
        logger.info(f"domain_id: {mem.domain_id} == {domain_id}: {mem.domain_id == domain_id}")
        if mem.domain_id == domain_id:
            db.delete(mem)
    db.commit()
    db.refresh(db_user)
    return db_user


def update_pending_user(db: Session, user_id:int, domain_id:int, role_name:str, status: str=None, full_name:str=None):
    # db_user = db.query(User).filter(User.id == user_id).first()
    db_user = (
        db.query(User)
        .options(selectinload(User.domain_memberships).selectinload(DomainMembers.domain))
        .filter(User.id == user_id)
        .one()
    )
    domain = db.query(Domain).filter(Domain.id==domain_id).first()
    if not domain:
        raise RuntimeError(f"Domain {domain_id} not found")

    membership = next(
        (mem for mem in db_user.domain_memberships if mem.domain_id == domain_id),
        None,
    )

    if role_name:
        role = get_or_create_domain_role(db, role_name)
        if membership:
            logger.info(f"updated user {db_user.username} role for {domain.name} to {role.name}")
            membership.role = role
        else:
            logger.info(f"added user {db_user.username} to database for {domain.name}")
            membership = DomainMembers(role=role, domain=domain)
            db_user.domain_memberships.append(membership)
    elif not membership:
        raise RuntimeError(f"Cannot add user {db_user.username} to {domain.name} without a role")

    if status is not None:
        db_user.status = status
    if full_name:
        db_user.fullname = full_name
    db.commit()
    db.refresh(db_user)
    return db_user

def update_mfa_user(db: Session,mfa_enabled: bool, user_id: int):
    logger.info(f"update_user_mfa_recovery user_id:{user_id} mfa_enabled: {mfa_enabled}")
    db_user = db.query(User).filter(User.id == user_id).first()
    db_user.mfa_enabled = mfa_enabled
    # db_user.mfa_recovery_hashes = json.dumps(plaintext_codes)   
    db.commit()
    db.refresh(db_user)
    return db_user

def set_user_password_hash(db: Session, username: str, hashed_pw: str):
    # db_user = db.query(User).filter(User.username == username).first().update(hashed_password=hashed_password)
    db_user = db.query(User).filter(User.username == username).first()
    db_user.hashed_password=hashed_pw
    db.commit()
    db.refresh(db_user)
    return db_user



def create_password_hash(password: str):
    hashed_password = pwd_context.hash(password)
    return hashed_password

def verify_password(plain_password: str, hashed_password: str):
    logger.info(f"plain: {plain_password} hashed: {hashed_password}")
    verified = pwd_context.verify(plain_password, hashed_password)
    logger.info(f"verified: {verified}")
    return verified
