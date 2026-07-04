# Venruk Implementation Program

Living engineering program that complements frozen VPAS architecture.

| Layer | Document | Answers |
|-------|----------|---------|
| **VPAS** | `docs/Venruk_VPAS/` | What is the architecture? |
| **Capability Registry** | `01_CAPABILITY_REGISTRY/` | What capabilities exist and where do they belong? |
| **Implementation** | `02_IMPLEMENTATION/` | What is implemented, what is missing, and what should Cursor build next? |
| **Releases** | `04_RELEASES/` | What ships to users? |

---

## Architectural Parts

| Part | Question |
|------|----------|
| Foundation | What exists? |
| Platform Core | How does the platform execute? |
| Platform Intelligence | What does the platform know? |
| Engineering Reasoning | What should the platform decide? |
| Engineering Experience | How should users experience those decisions? |
| Presentation | How is that experience rendered? |
| Engineering OS | How does the platform operate autonomously? |

---

## Canonical Build Order

```
Foundation
        │
        ▼
Platform Core
        │
        ▼
Platform Intelligence
        │
        ▼
Engineering Understanding
        │
        ▼
Engineering Reasoning
        │
        ▼
Engineering Experience
        │
        ▼
Presentation Platform
        │
        ▼
Engineering Operating System
        │
        ▼
Enterprise Platform
        │
        ▼
Future Platform
```

---

## Folder Map

| Folder | Purpose |
|--------|---------|
| `00_PROGRAM_FOUNDATION/` | Philosophy, generations, status model, dependency model |
| `01_CAPABILITY_REGISTRY/` | Capability inventory by architectural layer |
| `02_IMPLEMENTATION/` | Build order, matrix, gap matrix, Cursor guide |
| `03_SPRINTS/` | Sprint execution records |
| `04_RELEASES/` | Release notes and ship criteria |
