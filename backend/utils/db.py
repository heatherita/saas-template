from contextlib import contextmanager
import logging

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from .settings import DATABASE_URL, USE_SQLALCHEMY

logger = logging.getLogger(__name__)

Base = declarative_base()

engine = create_engine(DATABASE_URL, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

def get_session():
    if not USE_SQLALCHEMY:
        raise RuntimeError("DATABASE_URL is not set. Set DATABASE_URL env to enable SQLAlchemy.")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@contextmanager
def session_ctx():
    gen = get_session()
    db = next(gen)
    try:
        yield db
    finally:
        gen.close()

def get_engine():
    return engine

def get_base():
    return Base