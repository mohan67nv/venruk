"""CC-API-002 — ORM update from request form."""
from flask import request

from models import Profile


def update_profile(profile_id):
    profile = Profile.query.get(profile_id)
    profile.update(**request.form)
    return profile
