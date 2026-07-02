"""CC-API-006 — sensitive fields in response dict."""
def user_payload(user):
    return {
        "id": user.id,
        "email": user.email,
        "password_hash": user.password_hash,
    }
