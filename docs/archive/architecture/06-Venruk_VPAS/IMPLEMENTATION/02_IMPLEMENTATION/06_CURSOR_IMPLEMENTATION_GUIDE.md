# ==============================================================================
# CURSOR IMPLEMENTATION GUIDE
# ==============================================================================
#
# Document : 06_CURSOR_IMPLEMENTATION_GUIDE.md
#
# Version : 2.0
#
# Status : Living Document
#
# ==============================================================================
#
# Purpose
#
# Defines the canonical engineering workflow Cursor SHALL follow when
# implementing the Venruk Engineering Operating System.
#
# Cursor is responsible for implementation.
#
# Cursor is NOT responsible for architecture.
#
# VPAS defines architecture.
#
# Capability Registry defines implementation targets.
#
# Cursor verifies implementation against the repository.
#
# ==============================================================================

# Architecture Ownership

VPAS

Defines

• Architecture

• Boundaries

• Responsibilities

• Layering

• Future Vision

Architecture SHALL NOT be modified automatically.

==============================================================================

# Capability Ownership

Capability Registry defines

• Capabilities

• Dependencies

• Priority

• Target Generation

• Target Release

• Implementation Status

Cursor MAY update only implementation-related fields.

==============================================================================

# Step 1

Read VPAS.

Understand

• Platform Architecture

• Layer Responsibilities

• Capability Boundaries

• Engineering Principles

Never begin implementation without understanding architecture.

==============================================================================

# Step 2

Read Capability Registry.

Identify

Capability

Dependencies

Priority

Generation

Current Status

Remaining Work

Implementation Order

==============================================================================

# Step 3

Inspect the Repository.

Determine

Already Implemented

Partially Implemented

Missing

Technical Debt

Architecture Violations

Dead Code

Unused Modules

==============================================================================

# Step 4

Generate Implementation Status.

Update

Implementation Status

Overall Progress

Current Coverage

Remaining Work

Implementation Notes

Cursor Tasks

Never modify architectural definitions.

==============================================================================

# Step 5

Generate Implementation Artifacts.

Generate or update

Implementation Matrix

Gap Matrix

Dependency Graph

Module Mapping

Codebase Status

Architecture Compliance

Migration Plan

These documents SHALL always reflect the current repository.

==============================================================================

# Step 6

Implement Capability.

Follow

Canonical Build Order

Architectural Dependency Model

Capability Registry

Platform Contracts

Engineering Policies

Coding Standards

Never skip architectural dependencies.

==============================================================================

# Step 7

Validate Implementation.

Verify

Architecture Compliance

Unit Tests

Integration Tests

Performance

Security

Documentation

Capability Coverage

==============================================================================

# Step 8

Commit Progress.

Update

Implementation Status

Coverage

Progress

Completed Tasks

Remaining Tasks

Sprint Progress

==============================================================================

# Step 9

Repeat.

Continue until

Capability

↓

Generation

↓

Release

is complete.

==============================================================================

# Cursor SHALL

✓ Treat VPAS as immutable.

✓ Treat Capability Registry as the implementation checklist.

✓ Treat the repository as implementation truth.

✓ Verify implementation before modifying status.

✓ Generate implementation artifacts automatically.

✓ Follow canonical build order.

✓ Preserve architectural boundaries.

✓ Keep implementation synchronized with documentation.

==============================================================================

# Cursor SHALL NOT

✗ Invent architecture.

✗ Change VPAS automatically.

✗ Skip dependency order.

✗ Implement higher layers before lower layers.

✗ Remove architectural capabilities.

✗ Ignore implementation gaps.

✗ Mark work complete without repository verification.

==============================================================================

# Canonical Engineering Workflow

VPAS
        │
        ▼

Capability Registry
        │
        ▼

Repository Analysis
        │
        ▼

Codebase Status
        │
        ▼

Implementation Matrix
        │
        ▼

Gap Matrix
        │
        ▼

Sprint Planning
        │
        ▼

Implementation
        │
        ▼

Validation
        │
        ▼

Release
        │
        ▼

Next Capability

==============================================================================

# Engineering Principles

Architecture Truth

↓

Capability Registry

↓

Repository Truth

↓

Implementation Truth

↓

Release

The repository SHALL always be validated against VPAS.

VPAS remains the permanent architectural source of truth.

Capability Registry remains the permanent implementation catalog.

Cursor remains the implementation verification engine.
