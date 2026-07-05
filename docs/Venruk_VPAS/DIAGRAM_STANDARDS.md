# Venruk Architecture Diagram Standards

Permanent standards for all Venruk VPAS architecture diagrams. Derived from approved v4 sources in `image/new_version/`. Any diagram session reads this file first.

**Approved source-of-truth diagrams:**

- `full_stack_architectural_workflow_v4.mmd`
- `data_pipeline_flow_v2.mmd`
- `dependency_order.mmd`
- `event_spine_flow.mmd`
- `control_flow_sequence.mmd`

---

## Section 1: Color System

Colors are defined via Mermaid `classDef` declarations. Use these exactly — do not substitute lime green or yellow for Reasoning or Experience.

| Layer / Role | classDef | Fill | Stroke | Text |
|---|---|---|---|---|
| Surface (CLI, IDE, Web) | `surface` | `#f1f5f9` | `#475569` | `#334155` |
| API / Contract endpoints | `api` | `#ede9fe` | `#9333ea` | `#581c87` |
| Foundation (Part 01) | `foundation` | `#f8fafc` | `#64748b` | `#334155` |
| Platform Core | `core` | `#e0f2fe` | `#0284c7` | `#0369a1` |
| Platform Intelligence | `intel` | `#ecfeff` | `#06b6d4` | `#155e75` |
| Engineering Knowledge | `knowledge` | `#ccfbf1` | `#0d9488` | `#134e4a` |
| Engineering Understanding | `understanding` | `#dcfce7` | `#16a34a` | `#14532d` |
| Contract Plane | `contract` | `#f3e8ff` | `#9333ea` | `#581c87` |
| Engineering Reasoning | `reason` | `#bbf7d0` | `#166534` | `#14532d` |
| Engineering Experience | `experience` | `#fef3c7` | `#d97706` | `#78350f` |
| Presentation Platform | `present` | `#ffedd5` | `#ea580c` | `#9a3412` |
| Product Capabilities | `product` | `#fdf2f8` | `#c026d3` | `#86198f` |
| Engineering OS | `os` | `#dbeafe` | `#1e40af` | `#1e3a8a` |
| Enterprise Platform | `enterprise` | `#fce7f3` | `#db2777` | `#9d174d` |
| Persistence / Storage | `store` | `#fef3c7` | `#b45309` | `#78350f` |
| Event Bus | `event` | `#fee2e2` | `#dc2626` | `#991b1b` |
| Future / not implemented | `future` | `#f8fafc` | `#94a3b8` | `#64748b` |
| Legend / header notes | `legend` | `#f1f5f9` | `#cbd5e1` | `#475569` |
| Annotation notes (dependency) | `note` | `#f1f5f9` | `#cbd5e1` | `#475569` |
| Control flow emphasis | `control` | `#f3e8ff` | `#9333ea` | `#581c87` |

**Critical color rules (from v4 approval):**

- **Engineering Reasoning** → Dark Green (`reason`: `#bbf7d0` fill, `#166534` stroke). NOT lime green.
- **Engineering Experience** → Amber (`experience`: `#fef3c7` fill, `#d97706` stroke). NOT yellow.
- **Future capabilities** → `future` class uses `stroke-dasharray:5 5` (architecture) or `stroke-dasharray:6 4` (dependency diagram).

All `classDef` lines use `stroke-width:2px` except `legend`/`note` (`1px`) and `control` (`3px`).

### Canonical classDef declarations (machine-readable)

Used by `scripts/generate_dependency_diagram.py`. Do not edit without regenerating diagrams.

<!-- CLASSDEFS:BEGIN -->
```
    classDef foundation fill:#f8fafc,stroke:#64748b,stroke-width:2px,color:#334155
    classDef core fill:#e0f2fe,stroke:#0284c7,stroke-width:2px,color:#0369a1
    classDef intel fill:#ecfeff,stroke:#06b6d4,stroke-width:2px,color:#155e75
    classDef knowledge fill:#ccfbf1,stroke:#0d9488,stroke-width:2px,color:#134e4a
    classDef understanding fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d
    classDef contract fill:#f3e8ff,stroke:#9333ea,stroke-width:2px,color:#581c87
    classDef reason fill:#bbf7d0,stroke:#166534,stroke-width:2px,color:#14532d
    classDef experience fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#78350f
    classDef present fill:#ffedd5,stroke:#ea580c,stroke-width:2px,color:#9a3412
    classDef os fill:#dbeafe,stroke:#1e40af,stroke-width:2px,color:#1e3a8a
    classDef enterprise fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#9d174d
    classDef product fill:#fdf2f8,stroke:#c026d3,stroke-width:2px,color:#86198f
    classDef store fill:#fef3c7,stroke:#b45309,stroke-width:2px,color:#78350f
    classDef event fill:#fee2e2,stroke:#dc2626,stroke-width:2px,color:#991b1b
    classDef future fill:#f8fafc,stroke:#94a3b8,stroke-width:2px,stroke-dasharray:6 4,color:#64748b
    classDef note fill:#f1f5f9,stroke:#cbd5e1,stroke-width:1px,color:#475569
```
<!-- CLASSDEFS:END -->

### Full v4 classDef set (architecture diagrams only)

Additional classDefs from `full_stack_architectural_workflow_v4.mmd` not used in dependency diagrams:

```
    classDef surface fill:#f1f5f9,stroke:#475569,stroke-width:2px,color:#334155
    classDef api fill:#ede9fe,stroke:#9333ea,stroke-width:2px,color:#581c87
    classDef legend fill:#f1f5f9,stroke:#cbd5e1,stroke-width:1px,color:#475569
    classDef control fill:#f3e8ff,stroke:#9333ea,stroke-width:3px,color:#581c87
```

---

## Section 2: Node Shapes

| Shape | Mermaid syntax | Use for |
|---|---|---|
| Rounded rectangle | `["label"]` | Services, Coordinators |
| Rectangle | `["label"]` | Runtime components (same bracket form; styling via classDef) |
| Cylinder | `[("label")]` | Persistence, Storage |
| Hexagon | `{{"label"}}` | Registries |
| Diamond | `{"label"}` | Decision points |

Examples from approved diagrams:

```mermaid
pcc["PlatformCoreCoordinator<br/>ENG-0000"]:::core
snap[("Engineering Snapshot Store<br/>ENG-0005")]:::store
capreg{{"Capability Registry<br/>ENG-0008"}}:::core
```

---

## Section 3: Line Styles

| Style | Mermaid syntax | Meaning |
|---|---|---|
| Solid | `-->` | Data dependency |
| Dashed | `-.->` | Event flow / optional / cross-layer consume |
| Thick solid | `==>` | Primary control flow / build-order dependency |
| Dotted | `...` | Future / not yet implemented |

Dependency diagram legend (from approved `dependency_order.mmd`):

- `━━` thick solid = primary dependency
- `┄┄` dashed = cross-layer consume
- `┈┈` dotted = future

---

## Section 4: Diagram Type Rules

### Rule 1: Engineering Session

Engineering Session is a **runtime context subgraph**. It appears in `full_stack_architectural_workflow_v4.mmd` only. It does **not** appear in `dependency_order.mmd`.

**Reason:** `dependency_order.mmd` shows VPAS capability dependencies only. Engineering Session is not a VPAS capability.

### Rule 2: Contract Plane position

Contract Plane (`ENG-0007`) appears **exactly once** in dependency diagrams.

**Position:** after Engineering Understanding, before Engineering Reasoning.

```
eu --> cp --> rc
```

It does **not** also appear before Intelligence Coordinator. Showing `cp` twice creates a false dependency cycle.

### Rule 3: Reasoning module count

The number of reasoning modules shown in any diagram must match the count of `ENG-02xx` capabilities in `src/venruk/platform/eng_capability_catalog.py`.

Never hardcode reasoning module counts — always derive from the catalog:

```python
reasoning_modules = [c for c in catalog.values() if c.eng_id.startswith("ENG-02")]
```

### Rule 4: Data flow vs dependency diagrams

Every diagram must have a header comment declaring its type:

- **DATA FLOW** diagrams: show runtime data movement (`data_pipeline_flow_v2.mmd`)
- **DEPENDENCY** diagrams: show Capability Registry build order (`dependency_order.mmd`)

These are different things. Never mix them in one diagram.

### Rule 5: Memory position

**In DATA FLOW diagrams:**

```
Snapshot → Persistence → Engineering Memory → Workspace Builder → Engineering Workspace
```

**In DEPENDENCY diagrams:**

Engineering Workspace (`ENG-0003`) appears before Engineering Memory (`ENG-0004`) because `ENG-0004` depends on `ENG-0003` per the Capability Registry.

### Rule 6: Product Capabilities

Product Capabilities (PC-01 through PC-05, DDE) are **outside VPAS**. They appear in diagrams with dotted borders or as optional nodes. They consume VPAS; they are **not** VPAS layers.

Future capabilities use the `future` classDef with dashed stroke (`stroke-dasharray:5 5` or `6 4`).

---

## Section 5: Diagram File Registry

| File | Type | Shows |
|---|---|---|
| `full_stack_architectural_workflow_v4.mmd` | Master architecture | Full VPAS stack, Engineering Session, Knowledge, Understanding, Contract Plane, product surface |
| `data_pipeline_flow_v2.mmd` | Data flow (runtime) | Snapshot → persistence → memory → workspace → intelligence → reasoning → experience → presentation |
| `dependency_order.mmd` | Dependency order (Capability Registry) | ENG-* build sequence; no Engineering Session |
| `event_spine_flow.mmd` | Event flow | Three buses: platform, OS, presentation |
| `control_flow_sequence.mmd` | Control flow | Request-response sequence through coordinators |

HTML viewer: `image/new_version/generate_html_viewer.py` embeds all five diagrams.

---

## Section 6: Generation Rules

`dependency_order.mmd` is the **only** diagram that can be fully generated from the Capability Registry. The others require human authorship.

When regenerating `dependency_order.mmd`:

1. Read `src/venruk/platform/eng_capability_catalog.py` (`full_catalog()`) as the source of truth.
2. Read this `DIAGRAM_STANDARDS.md` for visual rules and classDefs.
3. Apply all rules above automatically.
4. Never hardcode capability counts — derive from catalog.
5. Write output to `image/new_version/dependency_order.mmd`.

```bash
python scripts/generate_dependency_diagram.py
python3 image/new_version/generate_html_viewer.py
```
