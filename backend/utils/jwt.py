from datetime import datetime, timedelta
import logging
from jose import jwt, JWTError

logger = logging.getLogger(__name__)

SECRET_KEY = "your-super-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7

def create_access_token(data: dict, expires_delta=None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def create_refresh_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str):
    try:
        logger.info(f"jwt decode token with token {token} and key {SECRET_KEY} and algorithm {ALGORITHM}")
        jwt_result = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        logger.info(f"jwt decode token result {jwt_result}")
        return jwt_result    
    except JWTError:
        logger.error(f"jwt decode token failed ")
        return None
