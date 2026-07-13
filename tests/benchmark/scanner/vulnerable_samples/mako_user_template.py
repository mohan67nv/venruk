"""CC-WEB-003 — Mako template from user string."""
from mako.template import Template


def render_mako(user_body):
    tpl = Template(user_body)
    return tpl.render()
