# Registry governance RFC

**Status:** ACCEPTED (MRP-08)  
**Owner:** Principal Architect

## Catalog

| Registry | Package | Owner | Stability |
|---|---|---|---|
| Scanner plugins | `scanners/registry.py` | Gen1 | stable |
| Copilot capabilities | `copilot/capabilities/registry.py` | Gen4 | stable / internal / experimental |
| Learning snapshots | `learning/snapshot.py` | Gen3 | stable |
| Store backends | `store/_factory.py` | Platform | stable |
| Fleet materialization | `fleet/materializer.py` | Platform | stable |
| Marketplace (preparatory) | `copilot/marketplace/` | Gen4 | experimental |

## Rules

1. New registries require an entry in this catalog before merge.
2. Experimental registries must not appear in Org+ deployment profiles.
3. Copilot registries must declare stability tier in module docstring.

Closes **AR-V1.1-10**, **AR-V1.1-11** (baseline).
