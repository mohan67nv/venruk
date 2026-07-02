"""CC-AUTH-003 — SQLAlchemy query.get with request id."""
from flask import request

from models import User


def get_profile():
    return User.query.get(request.args["id"])
