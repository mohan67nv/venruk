"""CC-HDR-002 — add_header with request-controlled Location value."""
from flask import Response


def redirect_header(request):
    resp = Response()
    resp.add_header("Location", request.args.get("next"))
    return resp
