# Capability Taxonomy RFC (MRP-04 / AS3)

**Status:** Accepted (Wave A)  
**Finding:** AR-RC1-3, AR-P6-G2  
**Date:** 2026-06-27

## Problem

Venruk uses multiple capability naming schemes across Gen4 copilot keys, platform inventory, MCP tools, and capability packs. Without a single resolver, new integrations risk ID drift.

## Decision

Four public namespaces; one canonical inventory name per capability:

| Namespace | Prefix example | Purpose |
|---|---|---|
| `copilot_capability_key` | `copilot_capability_key.review_pr` | Gen4 copilot routing |
| `capability_inventory_name` | `security.sast` | Platform inventory (canonical) |
| `platform_capability_id` | `platform_capability_id.security_sast` | REST/API stable IDs |
| `capability_pack_id` | `capability_pack_id.enterprise_security` | Buyer-facing packs |

MCP tools map to inventory names via alias table (e.g. `mcp.venruk_explain` → `devtools.explain`).

## Resolver

```python
from venruk.platform.capability_taxonomy import resolve_capability_alias

resolve_capability_alias("mcp.venruk_explain")  # → "devtools.explain"
resolve_capability_alias("security.sast")         # → "security.sast"
```

## Rules

1. New public capability IDs MUST use an RFC namespace or existing inventory name.  
2. Renames are forbidden; add aliases in `capability_taxonomy.py`.  
3. Inventory in `capability_inventory.py` remains the human-readable source of truth.

## Appendix — initial aliases

See `src/venruk/platform/capability_taxonomy.py`.
