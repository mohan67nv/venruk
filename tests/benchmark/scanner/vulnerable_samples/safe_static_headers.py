"""FP panel — static header assignment should stay quiet."""


def set_trace(response):
    response.headers["X-Trace-Id"] = "fixed-trace-id"
