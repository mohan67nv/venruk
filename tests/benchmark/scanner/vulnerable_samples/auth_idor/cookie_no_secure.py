"""CC-AUTH-010 — session cookie missing secure flag."""


def set_session(response, token):
    response.set_cookie("session", token, httponly=True)
