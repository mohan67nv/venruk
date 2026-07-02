"""FP panel — static log should stay quiet."""
import logging

logger = logging.getLogger(__name__)


def log_event():
    logger.info("service started successfully")
