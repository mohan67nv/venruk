"""CC-INJ-009 — SSRF via httpx."""
import httpx


def fetch(user_url):
    return httpx.get(user_url)
