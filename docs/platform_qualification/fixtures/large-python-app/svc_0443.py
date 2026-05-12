import os
def svc_443():
    return os.environ.get('KEY_443', '')
