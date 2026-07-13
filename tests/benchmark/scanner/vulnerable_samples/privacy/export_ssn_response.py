"""CC-PRV-009 — export returns SSN."""
def export_user(user):
    return {"name": user.name, "ssn": user.ssn}
