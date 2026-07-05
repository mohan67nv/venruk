"""FP panel — redacted structured log."""
import logging

logger = logging.getLogger(__name__)


def audit(user_id: str):
    logger.info("audit event", extra={"user_id": user_id})
