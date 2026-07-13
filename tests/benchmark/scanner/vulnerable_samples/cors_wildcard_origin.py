"""CC-WEB-007 — CORS wildcard with credentials."""
from flask_cors import CORS


def configure(app):
    CORS(app, origins="*", supports_credentials=True)
