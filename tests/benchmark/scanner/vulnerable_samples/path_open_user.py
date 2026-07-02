"""CC-INJ-007 — path traversal via open()."""
def read_file(user_path):
    return open(user_path).read()
