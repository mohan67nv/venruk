"""CC-LOGIC-002 — temp file delete=False."""
import tempfile


def spill_secret(data: bytes):
    tmp = tempfile.NamedTemporaryFile(delete=False)
    tmp.write(data)
    tmp.close()
