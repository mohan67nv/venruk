# ==============================================================================
# CURSOR IMPLEMENTATION GUIDE
# ==============================================================================

# Purpose

Defines the engineering workflow Cursor SHALL follow when implementing
Venruk.

==============================================================================

# Step 1

Read VPAS.

Never start implementation without understanding architecture.

==============================================================================

# Step 2

Read Capability Registry.

Identify

Capability

Dependencies

Current Status

Remaining Work

==============================================================================

# Step 3

Inspect current implementation.

Determine

Already Implemented

Partially Implemented

Missing

Technical Debt

==============================================================================

# Step 4

Update Capability Registry.

Update only

Implementation Status

Overall Progress

Current Implementation

Remaining Work

Cursor Tasks

Never modify architecture.

==============================================================================

# Step 5

Implement capability.

Follow

Architectural Dependency Model

Build Order

Contracts

Policies

==============================================================================

# Step 6

Validate

Architecture

Tests

Performance

Security

Documentation

==============================================================================

# Step 7

Repeat for next capability.

==============================================================================

# Cursor Rules

✓ Architecture is immutable.

✓ VPAS is the source of truth.

✓ Capability Registry is the implementation checklist.

✓ Never invent architecture.

✓ Never violate dependency order.

✓ Never skip Platform Core.

✓ Never implement higher layers before lower layers.

==============================================================================

Engineering Workflow

VPAS

↓

Capability Registry

↓

Inspect Code

↓

Update Status

↓

Implement

↓

Test

↓

Commit

↓

Repeat
