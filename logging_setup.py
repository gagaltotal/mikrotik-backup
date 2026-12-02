"""Application logging configuration."""
import logging
import os
from logging.handlers import RotatingFileHandler

import config

_configured = False


def setup_logging() -> None:
    """Configure root logging once (console + rotating file)."""
    global _configured
    if _configured:
        return

    os.makedirs(config.LOG_DIR, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        handlers=[
            logging.StreamHandler(),
            RotatingFileHandler(
                os.path.join(config.LOG_DIR, 'app.log'),
                maxBytes=10_485_760, backupCount=5,
            ),
        ],
    )
    _configured = True