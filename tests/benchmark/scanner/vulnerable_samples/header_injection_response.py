"""CC-HDR-001 — user input in response.headers assignment."""


def set_custom_header(request, response):
    response.headers["X-User-Trace"] = request.args["trace"]
