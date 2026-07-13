"""CC-AUTH-002 — FastAPI PATCH without auth dependency."""
from fastapi import FastAPI

app = FastAPI()


@app.patch("/profile")
def patch_profile(payload: dict):
    return payload
