"""CC-HDR-003 — set_cookie with user-controlled value."""


def reflect_cookie(request, response):
    response.set_cookie("pref", request.form["value"])
