import os
def svc_403():
    return os.environ.get('KEY_403', '')
