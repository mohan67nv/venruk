# Workspace subdocument schema

**Status:** ACCEPTED  
**MRP Sprint:** MRP-06 / AR AS6  
**Findings:** AR-V1-3, AR-G1-1  
**API version:** `workspace/2.1`

## Purpose

`EngineeringWorkspace` is a composed read model. Subdocuments provide versioned, typed slices so downstream surfaces (dashboard, IDE, fleet, runtime) consume stable payloads instead of re-interpreting raw scan fields.

## Subdocument types

| Key | Schema ID | Consumers |
|---|---|---|
| `review` | `review.v1` | Workflow, merge gates, IDE review panes |
| `runtime` | `runtime.v1` | Runtime bridge, K8s correlation |
| `dashboard` | `dashboard.v1` | Dashboard widgets, trends |
| `ide` | `ide.v1` | VS Code / JetBrains / CLI surfaces |
| `fleet` | `fleet.v1` | Fleet portfolio views |
| `capabilities` | `capabilities.v1` | Capability inventory, rule packs |

## Envelope shape

Each subdocument serializes as:

```json
{
  "schema_id": "review.v1",
  "version": "1",
  "payload": { }
}
```

Top-level workspace export adds `"subdocuments": { "review": {…}, … }` alongside legacy flat fields for backward compatibility.

## Versioning rules

1. Bump `WORKSPACE_API_VERSION` (currently `workspace/2.1`) when envelope or required payload keys change.
2. Additive payload keys do not require a schema bump; breaking renames require a new schema ID (e.g. `review.v2`).
3. Downstream modules **must not** parse raw `ScanResult` fields when a subdocument or Gen1 API exists — see [GEN1_3_WIRING_GUIDE.md](../GEN1_3_WIRING_GUIDE.md).

## Implementation

- Models: `src/venruk/workspace/models.py` — `WorkspaceSubdocument`, `WorkspaceSubdocuments`
- Builder: `src/venruk/workspace/builder.py` — populates subdocuments during `_assemble()`
