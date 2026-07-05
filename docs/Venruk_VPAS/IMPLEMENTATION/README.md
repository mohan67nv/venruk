# Venruk Implementation Program

Living engineering program that complements frozen VPAS architecture.

| Layer | Document | Answers |
|-------|----------|---------|
| **VPAS** | `docs/Venruk_VPAS/` | What is the architecture? |
| **Capability Registry** | `01_CAPABILITY_REGISTRY/` | What capabilities exist and where do they belong? |
| **Implementation** | `02_IMPLEMENTATION/` | What is implemented, what is missing, and what should Cursor build next? |
| **Releases** | `04_RELEASES/` | What ships to users? |

---

## Implementation Workflow

```
VPAS
      ↓
Capability Registry
      ↓
Cursor reads repository
      ↓
Current capability status
      ↓
Gap Matrix
      ↓
Implementation Plan
      ↓
Sprint
      ↓
Implementation
      ↓
Tests
      ↓
Release
      ↓
Next Generation
```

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

## VPAS Parts (Frozen Architecture)

| Part | Responsibility |
|------|----------------|
| Part 01 | Foundation (principles + cross-cutting services) |
| Part 02 | Platform Core (compute, persistence, workspace, contracts) |
| Part 03 | Platform Intelligence (engineering understanding) |
| Part 04 | Reasoning (decisions and recommendations) |
| Part 05 | Engineering Experience (adaptive user experience) |
| Part 06 | Presentation Platform (rendering and delivery) |
| Part 07 | Engineering Operating System (runtime orchestration and execution) |
| Part 08 | Enterprise Platform (organization, portfolio, governance, licensing) |
| Part 09 | Future Evolution (Engineering Genome, Digital Twin, autonomous evolution, Gen10+) |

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
| `02_IMPLEMENTATION/livetracker/` | **Live gap trackers** — per-layer ENG-* status through MVP |
| `02_IMPLEMENTATION/livetracker/00_README.md` | Index of all live trackers |
| `02_IMPLEMENTATION/livetracker/PART_02_PLATFORM_CORE_GAP_TRACKER.md` | Part 02 (ENG-0000…0011) |
| `02_IMPLEMENTATION/livetracker/PART_03_INTELLIGENCE_GAP_TRACKER.md` | Part 03 (ENG-0100…0114) |
| `02_IMPLEMENTATION/` | Build order, matrix, gap matrix, module mapping, sprint plan |
| `03_SPRINTS/` | Sprint execution records |
| `04_RELEASES/` | Release notes and ship criteria |
