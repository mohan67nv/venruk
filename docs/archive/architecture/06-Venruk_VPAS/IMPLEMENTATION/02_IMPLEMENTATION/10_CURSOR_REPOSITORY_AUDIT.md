# ==============================================================================
# IMPLEMENTATION PROGRAM
# ==============================================================================
#
# Document : 10_CURSOR_REPOSITORY_AUDIT.md
#
# Version : 2.0
#
# Status : Architecture Frozen
#
# Owner : Venruk Architecture Board
#
# Related VPAS :
#
# Entire VPAS
#
# ==============================================================================
#
# Purpose
#
# This document defines the canonical repository auditing workflow for
# Cursor.
#
# Cursor SHALL verify repository implementation against VPAS.
#
# Cursor SHALL NEVER define architecture.
#
# Cursor SHALL only verify implementation and generate implementation
# artifacts.
#
# Repository verification SHALL remain evidence-based.
#
# ==============================================================================

# 1. Vision

The repository represents implementation reality.

VPAS represents architectural truth.

Cursor bridges architecture and implementation.

Every repository audit SHALL produce an accurate implementation
assessment.

------------------------------------------------------------------------------

# 2. Audit Philosophy

VPAS

↓

Capability Registry

↓

Repository

↓

Cursor Verification

↓

Implementation Documents

↓

Engineering Execution

Architecture SHALL always drive implementation.

------------------------------------------------------------------------------

# 3. Audit Objectives

Every repository audit SHALL

Verify architectural compliance

Measure implementation coverage

Identify missing capabilities

Identify architecture drift

Validate dependency compliance

Identify technical debt

Generate implementation artifacts

Provide implementation recommendations

------------------------------------------------------------------------------

# 4. Audit Scope

Cursor SHALL inspect

Repository Structure

Source Code

Modules

Packages

Contracts

Interfaces

Configuration

Policies

Tests

Documentation

CI/CD

Infrastructure

Plugins

Build System

------------------------------------------------------------------------------

# 5. Audit Workflow

Step 1

Read

00_VPAS_MASTER_INDEX.md

↓

Step 2

Read relevant VPAS documents

↓

Step 3

Read Capability Registry

↓

Step 4

Analyze Repository

↓

Step 5

Generate Codebase Status

↓

Step 6

Generate Dependency Graph

↓

Step 7

Generate Implementation Matrix

↓

Step 8

Generate Gap Matrix

↓

Step 9

Generate Architecture Compliance

↓

Step 10

Recommend Engineering Tasks

------------------------------------------------------------------------------

# 6. Repository Verification

Cursor SHALL determine

Implemented Capabilities

Partially Implemented Capabilities

Missing Capabilities

Unused Modules

Duplicate Implementations

Architecture Violations

Dependency Violations

Contract Violations

Policy Violations

------------------------------------------------------------------------------

# 7. Repository Analysis

Cursor SHALL analyze

Directory Structure

Packages

Modules

Services

Engines

Registries

Policies

Contracts

Events

APIs

Storage

Runtime

Dependencies

------------------------------------------------------------------------------

# 8. Architecture Compliance

Cursor SHALL validate

Architecture Layers

Capability Ownership

Layer Boundaries

Dependency Rules

Contracts

Policies

Engineering Principles

Architecture SHALL never be inferred from source code.

------------------------------------------------------------------------------

# 9. Dependency Verification

Cursor SHALL

Build Dependency Graph

Validate Dependency Levels

Detect Circular Dependencies

Detect Missing Dependencies

Detect Invalid Dependencies

Verify Build Order

------------------------------------------------------------------------------

# 10. Capability Verification

For every capability Cursor SHALL determine

Architecture

Implementation

Tests

Documentation

Production

Repository Verification

Current Coverage

Remaining Work

Cursor Tasks

Capability Registry SHALL be updated using repository evidence only.

------------------------------------------------------------------------------

# 11. Implementation Coverage

Cursor SHALL calculate

Implemented Capabilities

Partially Implemented Capabilities

Missing Capabilities

Coverage Percentage

Coverage by Layer

Coverage by Generation

Coverage by Priority

------------------------------------------------------------------------------

# 12. Technical Debt Analysis

Cursor SHALL identify

Architecture Drift

Duplicate Logic

Dead Code

Unused Modules

Legacy Components

Missing Tests

Missing Documentation

Contract Violations

Policy Violations

Security Risks

------------------------------------------------------------------------------

# 13. Generated Artifacts

Every repository audit SHALL generate

Codebase Status

Dependency Graph

Implementation Matrix

Gap Matrix

Architecture Compliance Report

Implementation Recommendations

Engineering Task List

------------------------------------------------------------------------------

# 14. Implementation Recommendations

Recommendations SHALL include

Highest Priority Work

Dependency Order

Suggested Sprint

Affected Capabilities

Required Refactoring

Risk Assessment

Estimated Engineering Effort

------------------------------------------------------------------------------

# 15. Cursor Rules

Cursor SHALL

Read VPAS first.

Read Capability Registry.

Analyze repository.

Verify implementation.

Never modify VPAS.

Never invent architecture.

Never bypass dependencies.

Never assume implementation status.

Always preserve architectural integrity.

------------------------------------------------------------------------------

# 16. Audit Deliverables

The audit SHALL update

Capability Registry

Implementation Matrix

Gap Matrix

Codebase Status

Architecture Compliance

Dependency Graph

Migration Plan

Engineering Roadmap

------------------------------------------------------------------------------

# 17. Audit Frequency

Repository audits SHOULD be executed

Before every sprint

Before every release

After major refactoring

After architecture changes

Before production deployment

Before roadmap planning

------------------------------------------------------------------------------

# 18. Consumers

Engineering Teams

Architecture Board

Cursor

AI Coding Agents

Sprint Planning

Release Planning

Architecture Compliance

Engineering Leadership

------------------------------------------------------------------------------

# 19. Future Evolution

Future generations may introduce

Continuous Repository Verification

Autonomous Architecture Auditing

Continuous Capability Discovery

AI Engineering Reviews

Automatic Architecture Drift Detection

Self-Updating Gap Matrix

Engineering Health Intelligence

Engineering Genome Verification

==============================================================================

Architecture Principle

VPAS defines architecture.

Capability Registry defines implementation targets.

Repository defines implementation reality.

Cursor verifies repository implementation.

Implementation Matrix represents verified implementation coverage.

Gap Matrix represents verified implementation gaps.

Architecture SHALL always drive implementation.

Implementation SHALL never redefine architecture.

==============================================================================

The Cursor Repository Audit remains the canonical repository
verification process for the Venruk Engineering Operating System.

==============================================================================
