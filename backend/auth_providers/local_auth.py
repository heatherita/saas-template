# auth_providers/local_auth.py
from typing import Optional

from fastapi import Depends, HTTPException, Body
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_

from models.base import AuthProvider, Token, UserIn, StatusEnum
from passlib.context import CryptContext
from models.db_models import DomainMembers, User
from utils import jwt
from utils.jwt import create_access_token, create_refresh_token, decode_token
from dao.users_db import get_user_by_identifier
from utils.db import get_session
from utils.settings import ADMIN_EMAIL
import os, logging


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
logger = logging.getLogger(__name__)

class LocalAuth(AuthProvider):
    # prefer bcrypt_sha256 for new hashes (handles long passwords safely),
    # but allow legacy bcrypt so existing hashes still verify
    pwd_context = CryptContext(schemes=["bcrypt_sha256", "bcrypt"], deprecated="auto")

    def authenticate_identifier(self, user_in: UserIn, db: Session) -> User:
        logger.info("in authenticate_identifier")
        user = get_user_by_identifier(db, user_in.identifier)
        if user and self.pwd_context.verify(user_in.password, user.hashed_password):
            logger.info(f"in authenticate_identifier user: {user}")
            return user;
        return None;

    def require_mfa(self, user) -> bool:
        if user.mfa_enabled:
            logger.info(f"mfa enabled: {user.mfa_enabled}")
            return True
        return False # or user.mfa_enabled

    def issue_tokens(self, identifier: str) -> Token:
        logger.info(f"about to issue tokens {identifier}")
        new_access_token = create_access_token({"sub": identifier})
        new_refresh_token = create_refresh_token({"sub": identifier})
        logger.info(f"access_token {new_access_token} refresh_token {new_refresh_token} identifier {identifier}")
        # return {"access_token": new_access_token, "refresh_token": new_refresh_token, "token_type": "bearer", }
        return Token(
                    refresh_token=new_refresh_token,
                    access_token=new_access_token,
                    token_type="bearer"
                )


    def get_user(self, token: str, db: Session) -> User:    
        try:
            # logger.info(f"local_auth user id: {user.id} and passed id: {u.id}")
            logger.info(f"in local_auth get_user {token}")
            payload = decode_token(token)
            logger.info(f"in local_auth with payload {payload}")
            identifier = payload.get("sub")
            if not identifier:
                raise HTTPException(status_code=401, detail="Invalid token")
            user = (db.query(User)
            .options(joinedload(User.domain_memberships).joinedload(DomainMembers.domain))
            .filter(
                or_(User.username == identifier, User.email == identifier)).first())
            if user is None:
                raise HTTPException(status_code=401, detail="User not found")            
            return user
        except Exception:
            raise HTTPException(status_code=401, detail="Could not validate credentials")
        

    def refresh_token(self, token: str) -> Token:
        logger.info(f"refresh_token token {token}")
        try:
            payload = jwt.decode_token(token)
            identifier: str = payload.get("sub")
            if identifier:
                new_access_token = create_access_token({"sub": identifier})
                new_refresh_token = create_refresh_token({"sub": identifier})
                # return {"access_token": new_access_token,"refresh_token": new_refresh_token,"token_type": "bearer",}
                return Token(
                    refresh_token=new_refresh_token,
                    access_token=new_access_token,
                    token_type="bearer"
                )
        except Exception:
            pass
        return None

    def logout(self, token: str) -> None:
        return None
    
    



