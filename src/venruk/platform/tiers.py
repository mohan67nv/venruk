"""Billing tier enum — lightweight module (no composition/scanner imports)."""

from __future__ import annotations

from enum import Enum


class Tier(str, Enum):
    COMMUNITY = "community"
    FREE = "free"
    PRO = "pro"
    TEAM = "team"
    BUSINESS = "business"
    ENTERPRISE = "enterprise"
