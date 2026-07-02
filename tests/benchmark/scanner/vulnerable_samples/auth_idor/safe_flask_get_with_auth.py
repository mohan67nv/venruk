"""FP panel — Flask GET with login_required should stay quiet on missing mutating auth."""
from flask import Flask
from flask_login import login_required

app = Flask(__name__)


@app.route("/health", methods=["GET"])
@login_required
def health():
    return "ok"
