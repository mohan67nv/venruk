# CODING_STANDARD.md

**Document:** Coding Standard

**Category:** Engineering Standard

**Version:** 1.0

**Status:** Active

**Authority:** Mandatory

**Applies To:** Every source file, package, module, engine, service, CLI command, API endpoint, test, benchmark, and AI-generated contribution within Venruk.

---

# Purpose

This document defines the coding standards for the Venruk Engineering Intelligence Platform.

The objective is not merely to produce working software.

The objective is to produce software that remains:

* correct
* maintainable
* explainable
* deterministic
* performant
* extensible
* testable
* trustworthy

for the next decade.

Every contribution should make the codebase easier to understand rather than more difficult.

---

# Core Philosophy

Code is a long-term engineering asset.

Future engineers should spend more time understanding the engineering problem than understanding the implementation.

Readable code scales better than clever code.

Architecture scales better than optimization.

Consistency scales better than personal preference.

---

# Engineering Goals

Every implementation should maximize:

* Correctness
* Clarity
* Determinism
* Reusability
* Simplicity
* Performance
* Maintainability
* Testability
* Explainability
* Enterprise Readiness

No implementation should optimize one of these at the silent expense of another.

---

# Mandatory Rules

## MUST

Every new implementation MUST:

* compile
* pass all tests
* preserve backward compatibility unless intentionally versioned
* include documentation where appropriate
* preserve provenance
* follow platform architecture
* reuse existing intelligence whenever possible

---

## MUST NOT

Engineers MUST NOT:

* duplicate business logic
* duplicate repository traversal
* duplicate graph construction
* duplicate caching
* bypass the Platform API
* bypass the Repository Query Engine
* introduce hidden global state
* silently discard metadata
* silently discard engineering knowledge

---

# Architecture Before Code

Before writing code ask:

1. Does this already exist?

2. Can another subsystem answer this?

3. Is there already a canonical owner?

4. Will this still make sense after five years?

If any answer is uncertain, redesign before implementation.

---

# File Organization

Each file should have one primary responsibility.

Avoid "utility" files that become collections of unrelated functions.

Packages should represent engineering concepts, not implementation convenience.

Large files should be split by responsibility rather than arbitrary size.

---

# Class Design

Classes should:

* represent one engineering concept
* have one primary responsibility
* expose minimal public APIs
* hide implementation details
* remain easy to test
* remain easy to replace

Avoid "God Objects."

Prefer composition over inheritance.

---

# Function Design

Functions should:

* do one thing well
* have descriptive names
* avoid hidden side effects
* minimize parameters
* return deterministic results
* fail predictably

Prefer explicitness over cleverness.

---

# Immutability

Prefer immutable objects.

Mutable shared state should be minimized.

Engineering knowledge objects should always be immutable unless mutation is the explicit purpose of the component.

---

# Determinism

The same inputs should produce the same outputs.

Avoid:

* hidden randomness
* implicit timestamps
* environment-dependent behavior
* unordered iteration affecting results

If nondeterminism is unavoidable, document it explicitly.

---

# Error Handling

Errors should:

* be explicit
* contain actionable context
* preserve root causes
* avoid leaking implementation details
* distinguish expected failures from unexpected failures

Never silently ignore exceptions.

---

# Logging

Logs exist for engineers.

Log entries should answer:

* What happened?
* Why?
* Which component?
* Which version?
* Which entity?
* What should the engineer do next?

Sensitive information must never be logged.

---

# Naming

Names should describe engineering intent.

Avoid abbreviations unless universally understood.

Examples:

Good:

RepositoryQueryEngine

EngineeringKnowledgeContext

CapabilityDiscoveryEngine

Poor:

Mgr

Helper

Util

Misc

Temp

Data2

Meaningful names reduce documentation requirements.

---

# Dependencies

Every dependency introduces maintenance cost.

Before introducing a dependency ask:

* Can the standard library solve this?
* Can an existing platform component solve this?
* Will this dependency still be maintained in five years?

Minimize external dependencies.

---

# Performance

Performance should be considered during implementation.

Prefer:

O(1)

O(log N)

O(N)

Avoid:

O(N²)

Repeated allocation

Repeated deserialization

Repeated traversal

Repeated graph construction

Measure performance before optimizing.

---

# Memory

Memory is a first-class engineering resource.

Avoid:

* unnecessary copies
* duplicate graphs
* duplicate indexes
* unnecessary materialization
* long-lived temporary objects

Prefer lazy evaluation where appropriate.

---

# Resource Ownership

Every resource should have a clear owner.

Examples:

* caches
* indexes
* file handles
* database connections
* graph instances

Ownership ambiguity leads to resource leaks.

---

# Documentation

Every public API should explain:

* purpose
* inputs
* outputs
* assumptions
* limitations
* version compatibility

Comments should explain **why**, not restate **what** the code already says.

---

# AI-Generated Code

AI-generated code follows the same standards as human-written code.

Additional requirements:

* verify architectural alignment
* verify determinism
* verify security
* verify performance
* verify provenance propagation
* verify test coverage

AI assistance never replaces engineering judgment.

---

# Review Checklist

Before submitting code verify:

* Architecture is correct.
* Existing intelligence is reused.
* No duplicate ownership exists.
* Complexity is justified.
* Performance is acceptable.
* Trust metadata is preserved.
* Tests cover the change.
* Documentation remains accurate.

---

# Anti-Patterns

Avoid:

* God classes
* Feature envy
* Circular dependencies
* Hidden coupling
* Shared mutable global state
* Premature optimization
* Copy-paste programming
* Duplicate intelligence
* Duplicate traversal
* Magic constants
* Hidden configuration

Every anti-pattern should trigger architectural review.

---

# Definition of Excellent Code

Excellent code is:

* easy to understand
* easy to change
* easy to test
* difficult to misuse
* deterministic
* efficient
* observable
* explainable
* reusable

It should make future engineering easier rather than harder.

---

# Final Principle

Every commit should leave the codebase better than it was found.

Better may mean:

* simpler
* faster
* clearer
* safer
* more reusable
* better tested
* better documented
* more explainable

Small continuous improvements compound into long-term engineering excellence.

That is the coding standard expected of every contribution to the Venruk Engineering Intelligence Platform.
