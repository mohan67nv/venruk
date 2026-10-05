import os
def svc_404():
    return os.environ.get('KEY_404', '')
