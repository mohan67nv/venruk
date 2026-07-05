"""CC-PRV-003 — passport in log."""
import logging

logger = logging.getLogger(__name__)


def audit(passport_number: str):
    logger.info("passport scan %s", passport_number)
