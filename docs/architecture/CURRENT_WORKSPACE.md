# CURRENT_WORKSPACE.md

## Purpose

This document is the authoritative entry point for the current Venruk development workspace.

Every implementation sprint must read this document first.

Do not load unrelated architecture unless explicitly required.

---

# Current Development State

Current Branch

dev

Current Milestone

Phase 5

Current Sprint

Wave D (Enterprise Completion)

Current Status

Complete (Phase 5 permanently frozen — Platform Qualification next)

---

# Frozen Platform

The following architecture is permanently frozen.

* Platform Core
* Generation 1 — Repository Intelligence
* Generation 2 — Organization Intelligence
* Generation 3 — Engineering Learning
* Generation 4 — AI Engineering Copilot
* Platform Integration Sprint
* Phase 5 Architecture (v1.0.0)
* Sprint P5-2 (Rule Pack + SBOM Foundation)
* Sprint P5-3 (Specialist Analysis Foundation)
* Sprint P5-4 (Enterprise Governance Foundation)
* Sprint P5-5 (Developer Workflow Integration Platform)
* Wave B (Dashboard + IDE + Enterprise Validation)
* Wave C (Enterprise Product Layer — final Phase 5 wave)
* Wave D (Enterprise Completion — Phase 5 closure)

These components may be composed.

They must never be redesigned.

---

# Mandatory Reading

## Governance

* IMPLEMENTATION_PROTOCOL.md
* GENERATION_DEVELOPMENT_LIFECYCLE.md
* PLATFORM_ENGINEERING_CONSTITUTION.md

## Current Status

* PLATFORM_STATUS.md
* PHASE_STATUS.md
* BUILD_STATUS_GAP_MATRIX.md
* PLATFORM_CAPABILITIES.md

## Current Sprint

* PHASE5_ARCH_BLUEPRINT.md
* PHASE5_SPRINT_PLAN.md
* PHASE5_WAVEB_COMPLETION_REPORT.md
* PHASE5_FINAL_COMPLETION_REPORT.md

## Current ADR

* ADR-005

---

# Current Objective

Phase 5 is permanently frozen. Platform Qualification may begin.

Follow the frozen architecture. Composition only.

---

# Architecture Rules

* Composition over modification
* Public APIs only
* No duplicate intelligence
* No duplicate learning
* No duplicate orchestration
* No redesign of frozen generations

---

# Current Git Branch

dev

---

# Next Planned Sprint

Platform Qualification

Status

Not Started

---

# Notes

After Wave D completes:

* ✅ Enterprise integration completion (GitHub App, runtime correlation, live publishers)
* ✅ DORA, trends/compliance/policy dashboards, SBOM license engine
* ✅ MCP + REST explain/impact/reachability
* ✅ VS Code v0.2 + JetBrains scaffold
* ✅ Capability inventory + decision candidates (not Phase 6 IDs/records)
* ✅ RC1 = 0 — Enterprise certification PASS 91/100
* ✅ Phase 5 permanently frozen

## Phase 6 backlog (do not implement until after Platform Qualification)

* Capability IDs (`capability.security.sbom`, etc.)
* Versioned Capability Packs
