import datetime
import logging
import re
from urllib.parse import urlparse

from models.db_models import Domain, DomainMembers, User
from passlib.context import CryptContext
from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session
from utils.settings import SETUP_DOMAIN

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
logger = logging.getLogger(__name__)
_WS = re.compile(r"\s+")


def norm_data(s: str) -> str:
    if not s:
        return ""
    s = s.lower().strip()
    s = re.sub(r"[^\w\s]+", " ", s)
    return _WS.sub(" ", s)

def get_domain_by_email_domain(db: Session, domain_name: str):
    # return db.query(Domain).filter(urlparse(Domain.url).hostname == domain_name).first()
    return db.query(Domain).filter(Domain.url.like(f"%{domain_name}%")).first()

def get_domain_by_fullname(db: Session, domain_fullname: str):
    return db.query(Domain).filter(Domain.fullname == domain_fullname).first()

def get_domain_by_fullname_normalized(db: Session, domain_fullname: str):
    return db.query(Domain).filter(func.lower(Domain.fullname) == domain_fullname).first()

def get_domain_id(db: Session, domain_name: str):
    return db.query(Domain).filter(Domain.name == domain_name).first().id

def get_users_by_domain_id(db: Session, domain_id: int):
    return db.query(User).filter(and_(Domain.id == domain_id, DomainMembers.domain_id == domain_id, User.id == DomainMembers.user_id)).all()

def get_domain_by_name(db: Session, domain_name: str):
    return db.query(Domain).filter(Domain.name == domain_name).first()

def get_all_domains(db: Session):
        return db.query(Domain).all()
        

#not used but could be for registration
def find_domain_for_user(db: Session, *, username:str=None, email:str=None, domain_name:str=None) -> Domain:
    email_domain = email.split("@")[-1].lower()
    domain_norm = norm_data(domain_name)
    logger.info(f"new user with normalized org name: {domain_norm} and email domain: {email_domain}")
    domain = get_domain_by_email_domain(db, email_domain)
    # logger.info(f"found domain based on email domain {email_domain}")
    if not domain:
        domain = get_domain_by_fullname_normalized(db, domain_norm)
        # logger.info(f"found domain based on normalized organization {org_norm}")
    if not domain:
        domain = get_domain_by_name(db, SETUP_DOMAIN)
        # return None
    logger.info(f"found domain with name: {domain.fullname}")
    # if domain:
    return domain if domain else None
