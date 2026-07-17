from models.db_models import Base  # wherever your declarative Base is
from utils.db import engine

#usage: from host shell run:
# docker exec -it saas-portal-backend python /backend/scripts/init_postgres.py


  
# def init_db():
Base.metadata.create_all(bind=engine)
