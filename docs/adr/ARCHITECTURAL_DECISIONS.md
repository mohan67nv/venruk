# ARCHITECTURAL_DECISIONS.md

**Version:** 1.0

**Status:** Active

---

# Purpose

The Platform Engineering Constitution defines the permanent principles governing Venruk.

This document explains **why** major architectural decisions were made.

Architectural Decisions (ADRs) preserve engineering intent.

Future contributors should never need to infer architectural reasoning from source code or commit history.

Every major architectural decision receives an ADR.

The objective is not simply to record *what* changed.

The objective is to preserve *why* it changed.

---

# ADR Lifecycle

Every Architectural Decision follows:

Proposed

↓

Reviewed

↓

Accepted

↓

Implemented

↓

Deprecated (optional)

↓

Superseded (optional)

Architectural decisions are never deleted.

---

# ADR Template

Every ADR must contain:

## Title

## Status

## Context

What problem existed?

## Decision

What architectural decision was made?

## Alternatives Considered

Why were they rejected?

## Consequences

Positive

Negative

Trade-offs

## Platform Impact

Which engines are affected?

## Trust Impact

GDPR

SOC2

Determinism

Explainability

Auditability

Replayability

## Performance Impact

CPU

Memory

Complexity

Storage

Scalability

## Future Implications

How does this help future engines?

---

# Current Accepted ADRs

---

# ADR-001

Repository Query Engine is the sole owner of repository traversal.

Reason:

Prevent duplicated graph traversal, duplicated BFS/DFS logic, inconsistent repository views, and performance regressions.

Status:

Accepted.

---

# ADR-002

EngineeringIntelligencePlatform is the only public platform API.

Reason:

Consumers should not understand platform internals.

Internal engines remain replaceable.

Status:

Accepted.

---

# ADR-003

Engineering Knowledge Graph is append-only.

Reason:

Engineering history is institutional memory.

History must never be silently lost.

Status:

Accepted.

---

# ADR-004

Every intelligence engine must be deterministic.

Reason:

Enterprise trust requires reproducibility.

Same input must produce identical engineering intelligence.

Status:

Accepted.

---

# ADR-005

Trust metadata is mandatory.

Reason:

Every artifact must preserve provenance.

No engine may discard:

knowledge_version

engine_version

policy_version

tenant_id

repository_commit

config_hash

Status:

Accepted.

---

# ADR-006

Canonical Ownership

Every engineering concept has one owner.

Examples:

Reachability

Similarity

Impact

Repository Search

Timeline

Blast Radius

Capability Discovery

Consumers delegate.

Status:

Accepted.

---

# ADR-007

Platform before Features.

No feature may weaken the platform.

Platform quality always takes precedence over feature velocity.

Status:

Accepted.

---

# ADR-008

Engineering Intelligence must compound.

Every implementation increases the value of previous implementations.

The platform becomes smarter over time.

Status:

Accepted.

---

# ADR-009

Explainability is mandatory.

Every recommendation

Every decision

Every correlation

Every impact

must be explainable.

Black-box engineering intelligence is prohibited.

Status:

Accepted.

---

# ADR-010

Staleness Awareness

Engineering knowledge has temporal validity.

Consumers must know when knowledge was last confirmed.

The platform distinguishes:

Current

Historical

Stale

Archived

Status:

Accepted.

---

# Future ADRs

Examples:

ADR-011

AI Copilot Architecture

ADR-012

Multi-Repository Intelligence

ADR-013

Organization Intelligence

ADR-014

Policy Engine

ADR-015

Graph Database Adoption

ADR-016

Enterprise SaaS Architecture

ADR-017

Prompt Intelligence

ADR-018

Agent Intelligence

ADR-019

Distributed Knowledge Graph

ADR-020

Organizational Learning Engine

---

# Amendment Rules

An ADR is immutable once accepted.

Future architectural changes supersede previous ADRs.

Previous ADRs remain preserved for historical reasoning.

Architectural history is part of the platform's engineering memory.
