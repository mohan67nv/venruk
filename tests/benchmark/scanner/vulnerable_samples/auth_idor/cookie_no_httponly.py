"""CC-AUTH-009 — session cookie missing httponly."""


def set_session(response, token):
    response.set_cookie("session", token)
