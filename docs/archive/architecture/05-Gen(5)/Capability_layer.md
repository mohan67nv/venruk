

What is a Capability?

A capability is a named engineering function that Venruk provides.

Reachability Analysis

Taint Analysis

SBOM Generation

OWASP Benchmark

Architecture Drift Detection

Dependency Cycle Detection

Risk Scoring

Ownership Attribution

AI Prompt Injection Detection

Knowledge Graph

Correlation Engine

Review Engine

Governance Engine



Capability
Suggested Capability metadata

Each capability should have something like:
├── capability_id
├── name
├── category
├── generation
├── maturity
├── version
├── owner
├── description
├── inputs
├── outputs
├── evidence_schema
├── dependencies
├── consumers
├── benchmark_mapping
├── policy_mapping
├── documentation
├── feature_flag
└── lifecycle





Why a Capability Registry?

Today you might ask:

"Can Venruk detect SQL Injection?"

Tomorrow you'll ask:

"Which capability detects SQL Injection?"

The registry answers:

Capability ID:
SEC-REACH-001

Name:
Reachability Analysis

Category:
Security

Generation:
Gen3

Status:
Stable

Inputs:
Call Graph
CFG
Dependency Graph

Outputs:
Reachability Evidence

Consumers:
Review Engine
Risk Engine
Engineering Workspace

Now every part of Venruk knows exactly what produced a result.

Example

Suppose the Engineering Brief says:

Architecture Health

91/100

Where did that come from?

Instead of guessing:

Architecture Health

↓

Capability

ARCH-004

Architecture Drift Detection

The result is traceable.

Another example

Security finding:

Command Injection

Evidence becomes:

Produced By

Capability:
SEC-TAINT-003

Capability Version:
1.2.0

Generation:
Gen3

Confidence:
98%

That's enterprise-grade traceability.


Categories

Eventually your registry might look like:

Security

├── Reachability
├── Taint Analysis
├── Prompt Injection
├── Secret Detection
├── SBOM
Architecture

├── Dependency Cycles
├── Layer Violations
├── God Class Detection
├── Architecture Drift
Engineering

├── Tech Debt
├── Ownership
├── Code Quality
├── Maintainability
AI

├── AI Risk
├── AI Coaching
├── AI Refactoring
├── AI Review

How Phase 6 uses it

This is why we discussed:

Decision Records

↓

Capability IDs

↓

Capability Packs

↓

Business Policies

↓

Marketplace

For example:

A Decision Record might say:

Decision

Improve Architecture Health

Supported by

ARCH-002
ARCH-004
ENG-006

A Capability Pack could simply be a bundle:

Secure API Pack

SEC-001
SEC-004
SEC-008
REV-002

An enterprise policy might require:

Policy

Critical repositories must execute:

SEC-001
SEC-002
SEC-005
ARCH-003

No hardcoding required—the policy just references capability IDs.

My recommendation for now

Don't implement any runtime logic yet.

Simply ask Cursor to reserve the layer and define the interfaces.

For Phase 5, that means:

Create a Capability Registry layer between the Compute Plane and Persistence.
Define a Capability model with stable metadata (capability_id, name, category, version, generation, maturity, inputs, outputs, dependencies, consumers, etc.).
Ensure IntelligenceSnapshot stores capability references (IDs) rather than embedding capability definitions.
Do not implement Decision Records, Capability Packs, Marketplace, or Business Policies yet.
Keep the registry read-only and use it only as a metadata catalog and future extension point.
Design it so Phase 6 can add Decision Records, Capability Packs, Business Policies, and Marketplace support without modifying the existing architecture.

This is a small investment now that gives you a very clean foundation for the Phase 6 governance and extensibility features you've already planned.
