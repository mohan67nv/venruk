"""CC-PRV-008 — mixpanel identify with SSN kw."""
import mixpanel


def identify_user(mixpanel_client, ssn: str):
    mixpanel_client.identify("user-1", ssn=ssn)
