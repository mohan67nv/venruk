import os
def svc_80():
    return os.environ.get('KEY_80', '')
