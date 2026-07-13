import os
def svc_401():
    return os.environ.get('KEY_401', '')
