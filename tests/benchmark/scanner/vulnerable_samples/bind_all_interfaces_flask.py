"""CC-CFG-003 — bind to all interfaces."""
from flask import Flask

app = Flask(__name__)


def run():
    app.run(host="0.0.0.0", port=8080)
