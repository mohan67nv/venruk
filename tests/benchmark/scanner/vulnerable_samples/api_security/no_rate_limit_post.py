"""CC-API-004 — mutating POST without rate limit."""
from flask import Flask

app = Flask(__name__)


@app.post("/items")
def create_item():
    return {"created": True}
