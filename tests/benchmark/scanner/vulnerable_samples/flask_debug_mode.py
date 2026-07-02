"""CC-CFG-007 — Flask debug mode enabled."""
from flask import Flask

app = Flask(__name__)


def run():
    app.run(debug=True)
