"""CC-PRV-002 — SSN pattern in log message."""
import logging

logger = logging.getLogger(__name__)


def log_kyc(ssn):
    logger.warning(f"KYC failed for SSN {ssn}")
