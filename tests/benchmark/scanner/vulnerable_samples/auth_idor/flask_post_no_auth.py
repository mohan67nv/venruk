"""CC-AUTH-001 — Flask POST route without auth."""
from flask import Flask

app = Flask(__name__)


@app.route("/update", methods=["POST"])
def update_user():
    return "ok"
