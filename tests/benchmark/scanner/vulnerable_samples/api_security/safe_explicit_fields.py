"""FP panel — explicit field allow-list."""
from flask import request

from models import User


def create_user_safe():
    data = request.json or {}
    user = User(name=data.get("name"), email=data.get("email"))
    return user
