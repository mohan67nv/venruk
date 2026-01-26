# Dummy Web Framework (e.g. FastAPI / Flask)
from dummy_framework import app
import os

def check_secret():
    # Hardcoded secret that the scanner should catch
    aws_key = "AKIAIOSFODNN7EXAMPLE"
    return aws_key

@app.get("/login")
def login_route():
    # This route calls check_secret, so the secret is reachable!
    secret = check_secret()
    return {"status": "ok", "key": secret}

def dead_code():
    # This function is never called, so its secret is NOT reachable
    other_key = "AKIAIOSFODNN7EXAMPLE2"
    return other_key
