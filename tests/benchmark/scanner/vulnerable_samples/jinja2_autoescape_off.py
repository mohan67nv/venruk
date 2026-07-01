"""CC-WEB-001 — Jinja2 autoescape disabled."""
from jinja2 import Environment

env = Environment(autoescape=False)
