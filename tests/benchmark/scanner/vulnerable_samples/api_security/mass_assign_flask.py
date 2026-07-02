"""CC-API-001 — mass assignment via request.json unpack."""
from flask import request

from models import User


def create_user():
    user = User(**request.json)
    return user
