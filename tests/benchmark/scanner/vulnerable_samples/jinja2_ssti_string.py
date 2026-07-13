"""CC-WEB-002 — user-controlled Jinja2 template string."""
from flask import render_template_string


def render_user_template(user_html):
    return render_template_string(user_html)
