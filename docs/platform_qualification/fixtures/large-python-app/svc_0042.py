import os
def svc_42():
    return os.environ.get('KEY_42', '')
