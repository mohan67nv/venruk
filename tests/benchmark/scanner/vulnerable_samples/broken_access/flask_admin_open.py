"""CC-AUTH-006 — admin route without role guard."""
from flask import Flask

app = Flask(__name__)


@app.route("/admin/users", methods=["GET"])
def admin_users():
    return "users"
