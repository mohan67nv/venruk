# ==============================================================================
# Venruk Product Primitives
# Shared Product Concepts
# ==============================================================================

Version: 1.0

Status:
Approved

Owner:
Venruk Product Board

Classification:
Product Strategy

Architecture:
Consumes VPAS

==============================================================================

# Purpose

This document defines the canonical Product Primitives used across every
Venruk product capability.

These primitives provide a common language for

• Engineering Execution

• Engineering Knowledge Publishing

• Organization Learning

• Future Evolution

Product Primitives SHALL consume VPAS.

They SHALL NOT introduce new architectural layers.

==============================================================================

# Why Product Primitives Exist

Large software platforms become inconsistent when different teams invent
different terminology for the same concept.

Examples

Issue

Task

Repair

Fix

Recommendation

Patch

Resolution

All may describe the same engineering concept.

Venruk defines canonical product primitives so every capability uses
consistent terminology.

==============================================================================

# Product Primitive Hierarchy

Repository

↓

Engineering Session

↓

Engineering Workspace

↓

Engineering Intelligence

↓

Engineering Understanding

↓

Engineering Reasoning

↓

Engineering Execution

↓

Engineering Outcome

↓

Engineering Memory

↓

Knowledge Object

↓

Blueprint

↓

Organization Learning

==============================================================================

# Engineering Session

Purpose

Represents a single engineering request.

Examples

Pull Request Review

Repository Scan

Architecture Review

Blueprint Generation

Security Review

Auto Repair

Onboarding

Fields

Session ID

Repository

Commit SHA

Branch

Workspace

Organization

User

Trace ID

Feature Flags

Status

==============================================================================

# Engineering Workspace

Purpose

Represents the complete engineering context for a session.

Contains

Repository

Knowledge Graph

Memory

Capabilities

Evidence

Policies

Configuration

Workspace remains immutable during reasoning.

==============================================================================

# Engineering Insight

Purpose

A validated engineering observation.

Examples

Architecture Drift

Dependency Risk

Performance Bottleneck

Security Issue

Delivery Risk

Quality Problem

Insights SHALL always include

Evidence

Confidence

Traceability

==============================================================================

# Engineering Recommendation

Purpose

A proposed engineering action.

Examples

Upgrade dependency

Refactor module

Improve architecture

Reduce coupling

Increase test coverage

Every recommendation SHALL include

Reason

Evidence

Impact

Confidence

Risk

==============================================================================

# Root Cause

Purpose

Represents the actual engineering cause behind one or more observations.

Example

83 findings

↓

One vulnerable dependency

Root Causes SHALL remain independent from scanners.

==============================================================================

# Fix Plan

Purpose

Defines the strategy for solving a Root Cause.

Contains

Repair Strategy

Priority

Dependencies

Affected Components

Risk

Expected Outcome

==============================================================================

# Patch Candidate

Purpose

Represents one possible implementation.

Each candidate SHALL include

Patch

Complexity

Performance Impact

Architecture Impact

Security Impact

Confidence

==============================================================================

# Validation Result

Purpose

Represents engineering validation.

Validation includes

Compile

Tests

Security

Architecture

Performance

Benchmarks

Policies

Regression

Only validated patches proceed to Git Runtime.

==============================================================================

# Confidence Score

Purpose

Represents execution confidence.

Inputs

Historical Success

Repository Similarity

Architecture

Regression Risk

Validation

Security

Coverage

Outputs

Overall Confidence

Recommended Action

==============================================================================

# Engineering Outcome

Purpose

Represents the final result of engineering execution.

Examples

Merged

Rejected

Regression

Rollback

Improvement

Deferred

Every outcome SHALL update Engineering Memory.

==============================================================================

# Engineering Memory

Purpose

Stores validated engineering knowledge.

Memory includes

Successful Repairs

Rejected Repairs

Architecture Decisions

Historical Outcomes

Patterns

Lessons

Preferences

Engineering Memory is organizational.

Not conversational.

==============================================================================

# Learning Event

Purpose

Represents an improvement generated from Engineering Outcomes.

Examples

Confidence Improved

Pattern Discovered

Architecture Lesson

Recommendation Updated

Policy Improved

==============================================================================

# Knowledge Object

Purpose

Smallest reusable unit of engineering knowledge.

Examples

Architecture Component

Repository Capability

Risk

Decision

Pattern

Timeline Entry

Evidence

Metric

Knowledge Objects compose larger publications.

==============================================================================

# Blueprint

Purpose

A structured engineering publication.

Examples

Architecture Blueprint

Security Blueprint

Migration Blueprint

Repository Blueprint

Engineering Blueprint

Blueprints consist of many Knowledge Objects.

==============================================================================

# Engineering Report

Purpose

Human-readable engineering knowledge.

Examples

Architecture Review

CTO Report

Technical Debt Report

Investor Report

Executive Summary

Health Report

Engineering Reports SHALL remain continuously updated.

==============================================================================

# Engineering Passport

Purpose

Identity document for repositories.

Contains

Repository DNA

Technology Stack

Architecture

Capabilities

Timeline

Ownership

Health

Risk

==============================================================================

# Engineering Wisdom

Purpose

Represents validated organizational engineering understanding.

Engineering Memory

↓

Patterns

↓

Validation

↓

Learning

↓

Wisdom

Engineering Wisdom drives future recommendations.

==============================================================================

# Organization Pattern

Purpose

A recurring engineering behavior.

Examples

Recurring Security Risk

Deployment Failure Pattern

Architecture Drift

Dependency Hotspot

Ownership Gap

Patterns SHALL continuously evolve.

==============================================================================

# Product Primitive Relationships

Engineering Session

↓

Engineering Workspace

↓

Engineering Intelligence

↓

Engineering Insight

↓

Root Cause

↓

Fix Plan

↓

Patch Candidate

↓

Validation Result

↓

Engineering Outcome

↓

Engineering Memory

↓

Learning Event

↓

Knowledge Object

↓

Blueprint

↓

Engineering Report

↓

Engineering Wisdom

==============================================================================

# Product Capability Mapping

Engineering Execution

Consumes

Engineering Session

Root Cause

Fix Plan

Patch Candidate

Validation

Confidence

Outcome

------------------------------------------------------------

Knowledge Publishing

Consumes

Knowledge Object

Blueprint

Engineering Report

Engineering Passport

------------------------------------------------------------

Organization Learning

Consumes

Outcome

Memory

Learning Event

Patterns

Engineering Wisdom

------------------------------------------------------------

Gen10

Consumes

Everything above.

==============================================================================

# Design Principles

Every Product Primitive SHALL

Be reusable.

Be evidence driven.

Be versioned.

Be traceable.

Remain architecture independent.

Consume VPAS.

Never bypass Engineering Memory.

==============================================================================

# Future Extensions

Additional primitives may be introduced.

Existing primitives SHALL remain backward compatible.

New product capabilities SHALL reuse existing primitives before introducing
new concepts.

==============================================================================

# Guiding Principle

Product capabilities change.

Product primitives endure.

Every future Venruk capability SHALL build upon these shared concepts.

==============================================================================

END
