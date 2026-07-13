"""CC-API-007 — DRF api_view POST without permissions."""
from rest_framework.decorators import api_view


@api_view(["POST"])
def create_report(request):
    return {"ok": True}
