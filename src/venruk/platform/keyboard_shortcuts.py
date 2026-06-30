"""FND5 — keyboard shortcuts specification (server-side contract)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

KEYBOARD_SHORTCUTS: list[dict[str, str]] = [
    {"key": "?",         "scope": "global",   "action": "show_shortcuts",       "description": "Show keyboard shortcuts"},
    {"key": "/",         "scope": "global",   "action": "focus_search",         "description": "Focus workspace search"},
    {"key": "g e",       "scope": "global",   "action": "nav_engineering",      "description": "Go to Engineering mode"},
    {"key": "g s",       "scope": "global",   "action": "nav_security",         "description": "Go to Security mode"},
    {"key": "g f",       "scope": "global",   "action": "nav_fleet",            "description": "Go to Fleet mode"},
    {"key": "g p",       "scope": "global",   "action": "nav_pr",               "description": "Go to PR mode"},
    {"key": "g d",       "scope": "global",   "action": "nav_decisions",        "description": "Go to Decision mode"},
    {"key": "Escape",    "scope": "modal",    "action": "close_modal",          "description": "Close modal / overlay"},
    {"key": "r",         "scope": "global",   "action": "trigger_scan",         "description": "Trigger new scan"},
    {"key": "n",         "scope": "global",   "action": "open_notifications",   "description": "Open notifications"},
    {"key": "j",         "scope": "list",     "action": "next_item",            "description": "Next item in list"},
    {"key": "k",         "scope": "list",     "action": "prev_item",            "description": "Previous item in list"},
    {"key": "Enter",     "scope": "list",     "action": "select_item",          "description": "Select / open item"},
    {"key": "x",         "scope": "finding",  "action": "dismiss_finding",      "description": "Dismiss finding"},
    {"key": "a",         "scope": "finding",  "action": "accept_risk",          "description": "Accept risk"},
    {"key": "f",         "scope": "finding",  "action": "fix_finding",          "description": "Toggle fix panel"},
]


def get_keyboard_shortcuts() -> list[dict[str, str]]:
    return KEYBOARD_SHORTCUTS
