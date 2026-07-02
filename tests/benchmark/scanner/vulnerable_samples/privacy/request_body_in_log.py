"""CC-PRV-005 — request body in log."""
import logging
from flask import request

logger = logging.getLogger(__name__)


def webhook():
    logger.info(f"payload={request.json}")
