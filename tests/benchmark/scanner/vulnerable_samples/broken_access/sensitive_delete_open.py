"""CC-AUTH-007 — privileged delete handler without auth decorator."""
from flask import Flask

app = Flask(__name__)


@app.route("/delete_account", methods=["POST"])
def delete_account():
    return "deleted"
