import sys

from utils.logging_config import setup_logger
from dao.domains_db import get_all_domains
from models.db_models import Base  # wherever your declarative Base is
from utils.db import engine
import logging
from utils.db import SessionLocal
from services.migration_service import seed_bot_categories, seed_existing_documents

logger = logging.getLogger(__name__)
#usage: from host shell run:
# docker exec -it saas-portal-backend python /backend/scripts/seed_postgres.py


def main_bots():
    db = SessionLocal()
    setup_logger()
    seed_bot_categories(db)
    
    
def main_docs():
    if len(sys.argv) < 2:
        print("Usage: python script.py <word>")
        return

    arg = sys.argv[1]
    print(f"You passed: {arg}")
    db = SessionLocal()
    setup_logger()
    # domains = get_all_domains(db)
    # for domain in domains:
    #     logger.info(f"about to seed {domain.name}")
    #     seed_existing_documents(domain.name, db)
    
    domain_name = "stevepropes"
    logger.info(f"about to seed {domain_name}")
    seed_existing_documents(domain_name, db)

    db.commit()
    db.close()

if __name__ == "__main__":
    # main_docs()
    main_bots()
