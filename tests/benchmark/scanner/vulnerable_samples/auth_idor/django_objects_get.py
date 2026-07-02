"""CC-AUTH-004 — Django objects.get with request pk."""
from django.http import HttpResponse

from myapp.models import Invoice


def view_invoice(request):
    invoice = Invoice.objects.get(pk=request.GET["id"])
    return HttpResponse(str(invoice.id))
