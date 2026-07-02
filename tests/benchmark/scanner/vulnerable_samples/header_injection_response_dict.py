"""CC-HDR-004 — FastAPI-style Response headers dict with user input."""


def build_response(request):
    from starlette.responses import Response

    return Response(headers={"X-Session": request.cookies["sid"]})
