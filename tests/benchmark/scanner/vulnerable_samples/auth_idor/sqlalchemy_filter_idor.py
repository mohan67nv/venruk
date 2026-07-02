"""CC-AUTH-005 — filter_by id from request without tenant scope."""
from flask import request

from models import Document


def fetch_doc():
    return Document.query.filter_by(id=request.args["doc_id"]).first()
