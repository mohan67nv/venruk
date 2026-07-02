"""CC-API-005 — ORM model returned via jsonify."""
from flask import jsonify

from models import User


def get_user(user_id):
    user = User.query.get(user_id)
    return jsonify(user)
