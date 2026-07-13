"""CC-WEB-005 — JWT decode with verify disabled."""
import jwt


def decode_token(token):
    return jwt.decode(token, options={"verify_signature": False})
