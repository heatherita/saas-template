import logging
from logging.handlers import RotatingFileHandler
import os
import sys
from utils.settings import APP_NAME, BASE_LOG_PATH


def setup_logger():
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    if logger.handlers:
        return logger  # avoid duplicates

    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    os.makedirs(BASE_LOG_PATH, exist_ok=True)
    fh = RotatingFileHandler(
        os.path.join(BASE_LOG_PATH, "info.log"),
        maxBytes=10 * 1024 * 1024,
        backupCount=10,
        delay=True,               # open file lazily; helps with containers
    )
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    logger.addHandler(console)

    logging.getLogger(__name__).info("%s logging configured", APP_NAME)
    return logger
