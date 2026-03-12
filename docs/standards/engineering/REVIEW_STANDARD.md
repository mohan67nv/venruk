# REVIEW_STANDARD.md

**Document:** Engineering Review Standard

**Category:** Engineering Standard

**Version:** 1.0

**Status:** Active

**Authority:** Mandatory

**Applies To:** Every feature, engine, architectural change, API, intelligence capability, AI component, storage backend, deployment model, documentation update, and contribution to the Venruk Engineering Intelligence Platform.

---

# Purpose

Engineering reviews ensure that the platform evolves intentionally rather than accidentally.

Every significant change should improve the platform without weakening its architecture, trust, performance, maintainability, or long-term vision.

Reviews are part of engineering.

They are not administrative checkpoints.

---

# Vision

Every implementation should answer:

* Is this architecturally correct?
* Is it reusable?
* Is it deterministic?
* Is it trustworthy?
* Is it performant?
* Is it maintainable?
* Will it still make sense in ten years?

The objective is not to approve code.

The objective is to improve engineering decisions.

---

# Review Philosophy

Reviews should be:

* objective
* evidence-based
* constructive
* architecture-first
* future-oriented
* platform-aware

A review exists to improve the platform, not merely to find defects.

---

# Review Lifecycle

```text
Idea

↓

Architecture Design

↓

Architecture Challenge

↓

Implementation

↓

Engineering Review

↓

Intelligence Review

↓

Trust Review

↓

Performance Review

↓

API Review

↓

Product Review

↓

Release Review

↓

Lessons Learned
```

Every stage adds value.

Skipping stages creates technical debt.

---

# Mandatory Review Types

## Architecture Review

Questions:

* Does this strengthen the platform?
* Is the design modular?
* Are dependencies minimized?
* Are extension points clear?
* Can this survive ten years?

Architecture takes priority over implementation convenience.

---

## Intelligence Review

Questions:

* Does this create reusable engineering knowledge?
* Does it duplicate existing intelligence?
* Can Repository Query Engine already answer this?
* Can Knowledge Engine answer this?
* Can Memory answer this?
* Can Reasoning answer this?
* Can Correlation answer this?
* Can Evolution answer this?

Duplicate intelligence is prohibited.

---

## Trust Review

Questions:

* Is provenance preserved?
* Is explainability complete?
* Is replayability maintained?
* Is auditability preserved?
* Is trust metadata propagated?
* Is privacy respected?
* Are compliance implications understood?

Trust regressions are release blockers.

---

## Performance Review

Questions:

* CPU complexity
* Memory complexity
* Cache behavior
* Disk I/O
* Network I/O
* Allocation patterns
* Incremental behavior
* Parallelization opportunities

Performance should improve without sacrificing correctness.

---

## API Review

Questions:

* Is the API intuitive?
* Is it immutable?
* Is it deterministic?
* Is it versioned?
* Does it leak implementation details?
* Can it remain stable for years?

Public APIs are long-term contracts.

---

## Security Review

Questions:

* Least privilege?
* Secrets protected?
* Authorization enforced?
* AI constrained?
* Dependencies justified?
* Tenant isolation preserved?

Security is reviewed continuously.

---

## Compliance Review

Questions:

* Privacy preserved?
* Governance metadata complete?
* Regulatory implications documented?
* Evidence generated automatically?
* Retention defined?

Compliance is architectural.

---

## Product Review

Questions:

* Does this save developer time?
* Does it reduce engineering risk?
* Does it improve understanding?
* Does it strengthen the competitive moat?
* Will developers actually use it?

Every feature should provide measurable value.

---

# Multi-Perspective Review

Every major feature should be reviewed from at least the following perspectives:

* Principal Architect
* Distinguished Engineer
* Platform Architect
* Performance Engineer
* Security Architect
* AI Engineer (when applicable)
* Product Engineer

Different viewpoints reveal different risks.

---

# Architecture Challenge

Before implementation, actively attempt to reject the proposed design.

Ask:

* What if this grows to billions of knowledge objects?
* What if we have 500 repositories?
* What if AI models change?
* What if storage backends change?
* What if regulations evolve?
* What if the contributor leaves?

If a better design exists, prefer the stronger architecture.

---

# Evidence-Based Decisions

Review comments should include:

* rationale
* architectural impact
* trade-offs
* expected benefits
* identified risks

Subjective opinions should be distinguished from objective findings.

---

# Technical Debt Classification

Review findings should be classified as:

* RC1 (Release Blocker)
* V1 (Should Fix Before Release)
* V1.1 (Improve Soon)
* Future (Strategic Improvement)

Severity should reflect long-term platform impact.

---

# Self Review

Every contributor should review their own implementation before requesting external review.

Questions include:

* What assumptions did I make?
* What are the weaknesses?
* What would I redesign?
* Did I duplicate existing functionality?
* Did I preserve platform invariants?

Self-review is mandatory.

---

# Review Deliverables

Every significant feature should produce:

* architecture diagram
* dependency graph
* lifecycle description
* extension points
* compatibility strategy
* complexity analysis
* trust assessment
* rollback plan

Engineering decisions should be documented.

---

# Lessons Learned

After completion, capture:

* what worked well
* unexpected issues
* architectural improvements
* future opportunities
* new ADRs if applicable

Continuous learning strengthens the platform.

---

# Anti-Patterns

Avoid:

* approving code without understanding architecture
* reviewing implementation before design
* duplicate platform capabilities
* undocumented trade-offs
* subjective approvals
* architecture by accident
* "works on my machine" validation
* ignoring operational impact

Reviews should improve engineering quality, not merely satisfy process.

---

# Review Checklist

Before approval verify:

* Architecture is sound.
* Platform principles are preserved.
* Intelligence is reusable.
* Trust metadata is complete.
* Performance budgets are respected.
* APIs remain stable.
* Documentation is updated.
* Tests demonstrate correctness.
* Rollback is possible.
* Long-term maintainability has been considered.

If any answer is "no", continue iterating.

---

# Definition of Excellent Reviews

Excellent engineering reviews are:

* objective
* architectural
* evidence-based
* future-proof
* collaborative
* technically rigorous
* platform-aware
* trust-aware
* developer-friendly
* continuously improving

The best review is one that improves both the implementation and the engineer.

---

# Final Principle

Every review is an investment in the future of the platform.

Reviews should preserve the architectural integrity of Venruk while enabling innovation.

The goal is not to prevent change.

The goal is to ensure that every change strengthens the Engineering Intelligence Platform, compounds institutional knowledge, and increases trust for the next decade.
