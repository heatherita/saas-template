from datetime import datetime
from utils.api_helper import resolve_registration_role_name
from models.base import DomainIn, RegisterIn, StatusEnum,DomainCreateRequest
from sqlalchemy.orm import Session

from models.db_models import Domain, DomainMembers, User
from dao.users_db import (
    get_or_create_domain_role,
    get_user_membership,
    normalize_role_name,
    pwd_context,
    update_pending_user,
)
import json
import logging

logger = logging.getLogger(__name__)


def create_users_db(users_config: list[RegisterIn], domain_name:str, *, current_user_is_admin:bool, db: Session):
    result = []
    logger.info(f"creating {len(users_config)} users for domain {domain_name}")
    for i, user_data in enumerate(users_config):
        # p = RegisterIn(**user_data)
        user_result = create_user_db_with_domain(domain_name, user_data, current_user_is_admin=current_user_is_admin, db=db)
        result.append(user_result)
    return result


def create_user_db_with_domain(domain_name:str, p: RegisterIn, *, current_user_is_admin:bool, db: Session):
    logger.info(f"adding new user data for {p.username} in domain {domain_name}")

    mydomain = db.query(Domain).filter_by(name=p.domain_name).first()
    if not mydomain:
        raise RuntimeError(f"no domain named {p.domain_name}. Please contact customer support.")
    connect_user = db.query(User).filter_by(username=p.username).first()
    if connect_user:
        if current_user_is_admin:
            logger.error(f"username: {p.username} or email: {p.email} exists. Adding membership.")
            #a little shortcut to update user membership if user exists.If this breaks something, remove it.
            if(not get_user_membership(db,connect_user.id, mydomain.id)):                
                update_pending_user(db, connect_user.id, mydomain.id, p.role_name)
            return connect_user
        logger.error(f"username: {p.username} or email: {p.email} exists. Please choose another.")
        raise RuntimeError(f"Cannot setup account. Please contact customer support.")
    
    role_name = normalize_role_name(resolve_registration_role_name(p.role_name, is_admin=current_user_is_admin))
    logger.info(f"resolved role name {role_name}")
    
    role_obj = get_or_create_domain_role(db, role_name)
    myuser = User(username=p.username,
                hashed_password=pwd_context.hash(p.password),
                fullname=p.fullname,
                email=p.email,
                status=StatusEnum.active,
                date_created=datetime.now())
    membership = DomainMembers(user=myuser, domain=mydomain, role=role_obj)
    logger.info(f"added user {p.username} to database for {domain_name}")
    db.add_all([myuser, membership])
    db.commit()
    db.refresh(myuser)
    logger.info(f"added new user {myuser.username} with id {myuser.id}")
    return myuser

def create_user_db(p: RegisterIn, current_user_is_admin:bool, db: Session):
    logger.info(f"adding new user for {p.username} NO DOMAIN")

    connect_user = db.query(User).filter_by(username=p.username).first()
    if connect_user:
        if current_user_is_admin:
            logger.error(f"username: {p.username} or email: {p.email} exists. Returning existing user.")
            return connect_user
        logger.error(f"username: {p.username} or email: {p.email} exists. Please choose another.")
        raise RuntimeError(f"Cannot setup account. Please contact customer support.")
    myuser = User(username=p.username,
                hashed_password=pwd_context.hash(p.password),
                fullname=p.fullname,
                email=p.email,
                status=StatusEnum.active,
                date_created=datetime.now())
    logger.info(f"added user {p.username} to database")
    db.add(myuser)
    db.commit()
    db.refresh(myuser)
    logger.info(f"added new user {myuser.username} with id {myuser.id}")
    return myuser
    
    
#TDO: create pydantic DomainIn for domain creation
def create_domain_db(domain_name: str, domain_in: DomainIn, current_user_is_admin:bool, db: Session):
    result_json = {}
    print(f"adding new domain data for {domain_name} with data {domain_in}")

    # Step 1: add domains
    connect_domain = db.query(Domain).filter_by(name=domain_name).first()
    if connect_domain:
        if current_user_is_admin:
            logger.info(f"Domain name: {domain_name} exists. Returning existing domain.")
            return connect_domain
        logger.error(f"Domain name: {domain_name} exists. Please choose another.")
        raise RuntimeError(f"Cannot setup account organization. Please contact customer support.")
    if not connect_domain:
        mydomain = Domain(name=domain_name,
                          fullname=domain_in.fullname or domain_name,
                          description=domain_in.description,
                          email=domain_in.email or '',
                          city=domain_in.city or '',
                          country=domain_in.country or '',
                          state=domain_in.state or '',
                          url=domain_in.url or '',
                          slug=domain_name,
                          date_created=datetime.now())
        db.add(mydomain)
        
        db.commit()
        db.refresh(mydomain)
        logger.info(f"added new domain {mydomain.name} with id {mydomain.id}")
    return mydomain
