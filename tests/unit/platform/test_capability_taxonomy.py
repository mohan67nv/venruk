"""Capability taxonomy resolver tests (MRP-04 / AS3)."""

from venruk.platform.capability_taxonomy import resolve_capability_alias


def test_resolve_inventory_name_passthrough() -> None:
    assert resolve_capability_alias("security.sast") == "security.sast"


def test_resolve_mcp_alias() -> None:
    assert resolve_capability_alias("mcp.venruk_explain") == "devtools.explain"


def test_resolve_explicit_alias() -> None:
    assert resolve_capability_alias("gen4.explain_finding") == "devtools.explain"
