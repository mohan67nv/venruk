import os
def svc_365():
    return os.environ.get('KEY_365', '')
