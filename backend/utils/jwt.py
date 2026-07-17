from datetime import datetime, timedelta
import logging
from jose import jwt, JWTError
from utils.settings import JWT_SECRET_KEY

logger = logging.getLogger(__name__)

SECRET_KEY = JWT_SECRET_KEY
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7


def _secret_key() -> str:
    if not SECRET_KEY:
        raise RuntimeError("JWT_SECRET_KEY must be set")
    return SECRET_KEY

def create_access_token(data: dict, expires_delta=None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, _secret_key(), algorithm=ALGORITHM)

def create_refresh_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, _secret_key(), algorithm=ALGORITHM)

def decode_token(token: str):
    try:
        jwt_result = jwt.decode(token, _secret_key(), algorithms=[ALGORITHM])
        return jwt_result    
    except JWTError:
        logger.info("jwt decode token failed")
        return None
