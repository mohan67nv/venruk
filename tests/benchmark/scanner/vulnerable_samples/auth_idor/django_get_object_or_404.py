"""CC-AUTH-003 — get_object_or_404 with user-controlled id."""
from django.shortcuts import get_object_or_404

from myapp.models import Report


def export_report(request):
    return get_object_or_404(Report, pk=request.GET.get("report_id"))
