# API_STANDARD.md

**Document:** API Standard

**Category:** Architecture Standard

**Version:** 1.0

**Status:** Active

**Authority:** Mandatory

**Applies To:** Every public API, Platform API, Python interface, CLI interface, REST endpoint, GraphQL endpoint, MCP interface, SDK, plugin interface, AI interface, and future external integration within the Venruk Engineering Intelligence Platform.

---

# Purpose

APIs are the public language of the platform.

They survive longer than implementations.

Implementations may change.

Architectures may evolve.

Storage may change.

AI models may change.

Public APIs should remain stable.

This document defines how APIs are designed so that the platform remains maintainable for the next decade.

---

# API Philosophy

The purpose of an API is not to expose implementation.

The purpose of an API is to expose engineering capabilities.

Consumers should understand **what** the platform can do.

They should not understand **how** it is implemented.

---

# API Hierarchy

Venruk exposes multiple API layers.

```text
EngineeringIntelligencePlatform
        │
        ▼
Platform API
        │
        ├────────────┐
        ▼            ▼
Python SDK      REST API
        │            │
        ▼            ▼
CLI          IDE Plugins
        │            │
        └──────┬─────┘
               ▼
        AI Agents / MCP
```

Every consumer should depend on the highest practical abstraction.

---

# Single Platform Entry Point

The EngineeringIntelligencePlatform is the canonical public interface.

Consumers must never construct internal engines directly unless they are implementing platform internals.

Preferred:

```python
platform.reason()
platform.search(...)
platform.explain(...)
```

Avoid:

```python
ReasoningEngine(...)
KnowledgeEngine(...)
CorrelationEngine(...)
```

Platform internals remain replaceable.

---

# API Design Principles

Every API should be:

* deterministic
* immutable where practical
* self-describing
* versioned
* composable
* discoverable
* minimal
* consistent

Public APIs should optimize for clarity rather than cleverness.

---

# One Capability, One API

Every engineering capability should have one canonical owner.

Examples:

Repository Search

Capability Search

Similarity

Impact

Timeline

Blast Radius

Reasoning

Correlation

Evolution

Consumers delegate to the owner.

Duplicate public APIs are prohibited.

---

# Stable Contracts

Public APIs should evolve through additive changes.

Avoid:

* changing method semantics
* changing return meanings
* silently removing fields
* breaking consumers

Breaking changes require explicit versioning.

---

# Return Types

Public APIs should return rich domain objects.

Avoid:

* raw dictionaries
* loosely typed tuples
* ambiguous lists
* anonymous structures

Prefer immutable domain models with explicit semantics.

---

# Naming

Public names should describe engineering intent.

Good examples:

repository_health()

duplicate_check()

knowledge_reuse()

entity_history()

reason()

explain()

Avoid vague names such as:

run()

process()

execute()

handle()

manager()

helper()

---

# Versioning

Every public interface should expose version information where appropriate.

Versioning may include:

* platform_api_version
* engine_version
* knowledge_version
* schema_version
* memory_version
* policy_version

Consumers should be able to detect incompatible changes.

---

# Explainability

Every API producing engineering intelligence should support explanation.

Examples:

```python
platform.explain(entity_id)

platform.why(decision_id)

platform.evidence(recommendation_id)

platform.provenance(object_id)
```

Engineering intelligence without explanation is incomplete.

---

# Error Handling

Public APIs should fail predictably.

Errors should:

* be typed
* preserve context
* avoid leaking implementation details
* distinguish user errors from platform failures

Never use exceptions for normal control flow.

---

# Performance

APIs should minimize unnecessary work.

Preferred:

* lazy evaluation
* cached computation
* incremental execution
* immutable results
* shared indexes

Avoid repeated graph construction, repeated deserialization, or duplicate repository traversal.

---

# Thread Safety

Public APIs should document concurrency guarantees.

Where practical:

* immutable objects
* read-only operations
* explicit synchronization for mutable state

Concurrency behavior must never be ambiguous.

---

# AI & Agent Interfaces

Future AI integrations (Copilot, MCP, autonomous agents) should use the same Platform API.

AI integrations must never bypass:

* Repository Query Engine
* Knowledge Engine
* Platform trust mechanisms
* Provenance
* Auditability

Agents are consumers, not privileged components.

---

# Trust Requirements

Every API that returns persisted intelligence should preserve:

* provenance
* timeline
* replayability
* explainability
* confidence
* knowledge version
* policy version
* repository commit
* trust metadata

APIs must never silently discard trust information.

---

# Security

Public APIs must:

* validate inputs
* sanitize external data
* enforce authorization
* avoid exposing internal implementation details
* fail securely

Security should be part of API design, not an afterthought.

---

# Observability

Every significant API should support:

* metrics
* diagnostics
* tracing
* audit events
* performance timing

Operational visibility is part of the API contract.

---

# Documentation

Every public API should document:

* purpose
* parameters
* return types
* exceptions
* performance characteristics
* version compatibility
* examples
* limitations

Documentation should evolve alongside the API.

---

# Anti-Patterns

Avoid:

* God APIs
* duplicate endpoints
* hidden side effects
* mutable return objects
* boolean flag explosions
* leaking internal engine classes
* exposing storage implementation details

Every API should represent an engineering capability, not an implementation shortcut.

---

# API Review Checklist

Before introducing a public API verify:

* Is there already a canonical owner?
* Is the abstraction correct?
* Does it expose capabilities rather than implementation?
* Is it deterministic?
* Is it versioned?
* Does it preserve trust metadata?
* Is the return type immutable?
* Is it explainable?
* Is it future-compatible?

If any answer is "no", redesign before implementation.

---

# Definition of an Excellent API

An excellent API:

* is easy to discover
* is difficult to misuse
* survives implementation changes
* hides unnecessary complexity
* encourages correct engineering
* composes naturally with other platform APIs

Consumers should think in terms of engineering problems, not platform internals.

---

# Final Principle

The EngineeringIntelligencePlatform is the public face of Venruk.

Every API should make the platform feel:

* coherent
* trustworthy
* predictable
* performant
* explainable

The best API is one that remains understandable and valuable long after its original implementation has evolved.
