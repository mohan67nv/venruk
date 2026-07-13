"""CC-PRV-001 — email logged without redaction."""
import logging

logger = logging.getLogger(__name__)


def log_signup(email):
    logger.info(f"New signup for {email}")
