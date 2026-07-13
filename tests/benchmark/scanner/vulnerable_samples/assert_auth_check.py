"""CC-CFG-001 — assert used for auth check."""


def view(request):
    authenticated = request.user.is_authenticated
    assert authenticated
    return "ok"
