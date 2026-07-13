"""CC-AUTH-001 — Flask PUT without login."""
from flask import Flask

app = Flask(__name__)


@app.route("/settings", methods=["PUT"])
def update_settings():
    return "updated"
