"""CC-WEB-004 — mark_safe with dynamic content."""
from django.utils.safestring import mark_safe


def render_html(user_html):
    return mark_safe(user_html)
