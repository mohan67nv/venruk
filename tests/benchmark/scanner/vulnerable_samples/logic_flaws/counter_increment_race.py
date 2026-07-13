"""CC-LOGIC-006 — counter increment race."""
request_counter = 0


def handle_request():
    global request_counter
    request_counter += 1
    return request_counter
