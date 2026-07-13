"""CC-PRV-004 — credit card in log."""
import logging

logger = logging.getLogger(__name__)


def charge(card_number: str):
    logger.warning("declined card 4111-1111-1111-1111")
