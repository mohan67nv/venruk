"""CC-AUTH-008 — Django function view POST without login_required."""
from django.http import HttpResponse


def settings_post(request):
    if request.method == "POST":
        return HttpResponse("saved")
    return HttpResponse("method not allowed", status=405)
