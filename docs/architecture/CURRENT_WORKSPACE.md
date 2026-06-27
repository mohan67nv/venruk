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

P5-4

Current Status

Not Started (P5-3 frozen 2026-06-27)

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
* PHASE5_P5-3_COMPLETION_REPORT.md

## Current ADR

* ADR-005

---

# Current Objective

Implement Sprint P5-4 only.

P5-3 is frozen — do not modify P5-3 deliverables without ADR amendment.

Follow the frozen architecture.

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

P5-4

Status

Not Started

---

# Notes

After Sprint P5-3 completes:

* ✅ Reject-first gap audit — RC1 = 0
* ✅ RC certification — PASS 93/100
* ✅ Sprint P5-3 frozen
* ✅ PLATFORM_STATUS, PHASE_STATUS, BUILD_STATUS_GAP_MATRIX, PLATFORM_CAPABILITIES updated

After Sprint P5-4 completes:

* Perform reject-first gap audit
* Resolve RC1 findings
* Execute RC certification
* Freeze Sprint P5-4
