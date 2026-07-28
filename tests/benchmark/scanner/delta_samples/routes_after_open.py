"""Delta sample — new open POST route added."""

from flask import Flask

app = Flask(__name__)


@app.route("/api/reports", methods=["POST"])
def create_report():
    return {"ok": True}
