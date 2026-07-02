"""CC-API-003 — sensitive admin route without rate limit."""
from flask import Flask

app = Flask(__name__)


@app.route("/admin/delete-user", methods=["POST"])
def admin_delete():
    return {"ok": True}
