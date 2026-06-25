# Trust Foundation Architecture (TF-1)

**Status:** Architecture RFC — Design Contract
**Revision:** 1.0
**Date:** 2026-06-25
**Author:** Principal Architect
**Classification:** Core Architecture Document

---

## Abstract

This document establishes the permanent Trust Foundation architecture for Venruk,
the Engineering Intelligence Platform. The Trust Foundation is not a feature. It is
the architectural contract that every future subsystem — Intelligence Engines,
Repository Query Engine, Knowledge Graph, Dashboard, Enterprise API, AI Copilot,
Multi-Tenant Cloud, and AI Governance modules — must conform to.

This document does not implement any Trust Foundation component. It defines the
architecture, the pillar responsibilities, the object lifecycle, the integration
rules, and the phased implementation roadmap that will govern all future development.

---

## Status of This Document

This is an architecture RFC. It defines permanent design contracts. Future
implementation phases (TF-2 through TF-N) will implement specific pillars.
No pillar may be implemented in a manner that violates the contracts defined here.

Any deviation from this document requires a superseding architecture RFC.

---

## Table of Contents

1. [Motivation](#1-motivation)
2. [Trust Foundation Overview](#2-trust-foundation-overview)
3. [Architectural Position](#3-architectural-position)
4. [Trust Pillars](#4-trust-pillars)
   - 4.1  Identity
   - 4.2  Provenance
   - 4.3  Auditability
   - 4.4  Versioning
   - 4.5  Explainability
   - 4.6  Reproducibility
   - 4.7  Privacy
   - 4.8  Encryption
   - 4.9  Data Governance
   - 4.10 Multi-Tenancy
   - 4.11 RBAC
   - 4.12 Compliance
   - 4.13 Retention
   - 4.14 Integrity
   - 4.15 Signing
   - 4.16 Policy
   - 4.17 AI Governance
5. [Object Lifecycle](#5-object-lifecycle)
6. [Trust Architecture Diagram](#6-trust-architecture-diagram)
7. [Architectural Rules](#7-architectural-rules)
8. [Enterprise Regulatory Readiness](#8-enterprise-regulatory-readiness)
9. [Cloud Deployment Architecture](#9-cloud-deployment-architecture)
10. [Package Layout (Future)](#10-package-layout-future)
11. [Integration Strategy for Intelligence Engines](#11-integration-strategy-for-intelligence-engines)
12. [Phased Implementation Roadmap](#12-phased-implementation-roadmap)
13. [Compatibility Assessment](#13-compatibility-assessment)
14. [Open Questions](#14-open-questions)

---

## 1. Motivation

### 1.1 Why a Trust Foundation

Venruk currently holds deep knowledge about codebases: every finding, every attack
path, every reachability verdict, every architecture decision. As the platform grows
toward Enterprise SaaS, Multi-Tenant Cloud, and AI Governance, this knowledge
becomes a high-value, high-sensitivity asset subject to:

- **Regulatory requirements** — GDPR, SOC2, ISO27001, CRA, NIS2, DORA, PCI-DSS,
  HIPAA, FedRAMP impose obligations around data residency, retention, audit trails,
  access control, and breach notification.
- **Enterprise procurement requirements** — Fortune 500 procurement teams require
  documented evidence of RBAC, audit logging, encryption at rest and in transit,
  data isolation, and disaster recovery.
- **AI governance** — Regulators (EU AI Act, NIST AI RMF, ISO 42001) require that
  AI-assisted analysis decisions be explainable, reproducible, and auditable.
- **Multi-tenancy** — A SaaS model requires strict data isolation between tenants.
  A leak of one customer's scan results to another customer is a catastrophic event.
- **Supply chain trust** — Findings emitted by Venruk may be used to gate
  production deployments. If an adversary can alter a finding without detection,
  the integrity of the entire CI/CD pipeline is compromised.

### 1.2 The Cost of Retrofitting

Every major platform that ignored trust architecture early paid a severe
retrofitting cost:
- Schemas without tenant_id require full database migrations at scale.
- Audit trails added after the fact are incomplete and legally inadmissible.
- RBAC bolted on after API design requires rewriting every endpoint.
- Encryption added after storage design forces re-keying of all stored data.

This document prevents that cost by establishing the contract now, before the
platform reaches a scale where retrofitting becomes prohibitive.

### 1.3 Scope

This document covers **architectural design only**. It does not implement:
- RBAC enforcement code
- Audit logging infrastructure
- Encryption key management
- Multi-tenant data stores

Those are TF-2 through TF-N deliverables.

---

## 2. Trust Foundation Overview

The Trust Foundation is the lowest-level architectural layer in Venruk. It provides
the cross-cutting concerns that every other layer depends on but should not implement
independently.

```
┌─────────────────────────────────────────────────────────────────┐
│                     Intelligence Engines                         │
│   Attack Path · Reachability · Architecture · Secret · SAST     │
├─────────────────────────────────────────────────────────────────┤
│                  Repository Query Engine                         │
│   RepositoryQueryEngine · FindingFilter · RiskResult            │
├─────────────────────────────────────────────────────────────────┤
│                   Intelligence Context Layer                     │
│   IntelligenceContextProvider · IntelligenceContext             │
├─────────────────────────────────────────────────────────────────┤
│                    Knowledge Graph                               │
│   Nodes · Edges · Traversal · Ownership Graph                   │
├─────────────────────────────────────────────────────────────────┤
│                   Intelligence Store                             │
│   FilesystemStore · StoreFactory · ScanManifest · StoreIndex    │
├─────────────────────────────────────────────────────────────────┤
│ ██████████████████ TRUST FOUNDATION ██████████████████████████  │
│  Identity · Provenance · Auditability · Versioning              │
│  Explainability · Reproducibility · Privacy · Encryption        │
│  Data Governance · Multi-Tenancy · RBAC · Compliance            │
│  Retention · Integrity · Signing · Policy · AI Governance       │
├─────────────────────────────────────────────────────────────────┤
│                         Storage                                  │
│   Filesystem · PostgreSQL · Supabase · S3 · Azure · GCS         │
└─────────────────────────────────────────────────────────────────┘
```

The Trust Foundation sits between the Intelligence Store and the physical storage
backends. Every artifact that crosses that boundary must conform to Trust Foundation
contracts.

---

## 3. Architectural Position

### 3.1 Relationship to Existing Components

| Component | Trust Foundation relationship |
|-----------|-------------------------------|
| `ScanResult` | Must carry `provenance`, `tenant_id`, `schema_version` |
| `Finding` | Must carry `owner`, `integrity_hash`, `provenance` |
| `AttackPath` | Must carry `created_by` (engine version), `reproducibility_seed` |
| `IntelligenceStore` | Must enforce retention policies and encrypt at rest |
| `StoreFactory` | Must inject tenant context into every store operation |
| `RepositoryQueryEngine` | Must enforce RBAC on every query result |
| `IntelligenceContextProvider` | Must emit audit events on every load |
| Enterprise API | Must be tenant-aware on every endpoint |
| Dashboard | Must enforce RBAC on every rendered finding |

### 3.2 What Trust Foundation Is NOT

- It is not a feature toggle.
- It is not a plugin or add-on.
- It is not optional for any persisted entity.
- It does not belong to a single team or module.
- It is not a one-time audit checklist.

The Trust Foundation is an **architectural contract** enforced by convention,
schema rules, and eventually by runtime guards.


---

## 4. Trust Pillars

Each pillar defines: **Purpose**, **Architecture**, **Responsibilities**, **Future Implementation**, and **Intelligence Engine Integration**.

---

### 4.1 Identity

**Purpose**
Every actor that creates, reads, modifies, or deletes an artifact must be
identified. Every artifact must record who created it. Anonymous operations
are forbidden in a compliant deployment.

**Architecture**
```
Actor (human | service | engine | CI-bot)
    ↓
Identity Provider (IDP: OIDC / SAML / API key / mTLS)
    ↓
Identity Token {subject, issuer, tenant_id, roles, expiry}
    ↓
Identity Context (injected into every operation)
    ↓
Persisted in: ScanResult.provenance.actor_id
              Finding.provenance.actor_id
              AuditEvent.actor
```

**Responsibilities**
- Every scan must record the `actor_id` of the initiator.
- Every store write must record the `actor_id` of the writer.
- Every API request must carry an authenticated identity token.
- Service identities (CI pipelines, scanners) are first-class actors with
  their own service account IDs.

**Future Implementation**
- TF-2: `IdentityContext` dataclass injected into `ScanService`, `StoreWriter`.
- TF-3: OIDC integration for enterprise SSO.
- TF-4: Service account management for CI/CD pipelines.

**Intelligence Engine Integration**
Every Intelligence Engine must accept an optional `identity_context` parameter.
When provided, the engine records `actor_id` in every emitted artifact.
Engines must not block on missing identity in development mode; they must fail
hard in `COMPLIANCE_MODE=strict`.

---

### 4.2 Provenance

**Purpose**
Every artifact must carry a complete chain of custody: who created it, what
engine version produced it, from which source input, at what time, and under
what configuration. Provenance is the foundation for reproducibility and audit.

**Architecture**
```
Provenance {
    actor_id:         str        # Identity of the initiator
    engine_id:        str        # "venruk-sast-v1.2.3"
    engine_version:   str        # semver of the engine
    source_commit:    str | None # Git SHA of the scanned repo
    source_branch:    str | None
    scan_profile:     str | None # "ci-fast", "full-audit"
    timestamp:        datetime   # UTC ISO-8601
    parent_scan_id:   str | None # For incremental / re-scans
    configuration_hash: str      # SHA-256 of active ruleset config
}
```

**Responsibilities**
- `ScanResult` must embed a `Provenance` object (currently partially implemented
  via `metadata`; TF-2 will promote this to a first-class field).
- Every `Finding` must carry `provenance.engine_id` to distinguish SAST vs.
  secret scanner vs. AI-assisted findings.
- The `IntelligenceStore` must preserve provenance across serialization.

**Future Implementation**
- TF-2: Promote `provenance` to a top-level required field on `ScanResult`.
- TF-3: Provenance chain for AI-assisted findings (links to model version).
- TF-4: Cross-scan provenance graph for incremental analysis.

**Intelligence Engine Integration**
Every engine must emit a `Provenance` object alongside its findings.
The `RepositoryQueryEngine` must expose `engine.provenance(finding_id)` to
allow consumers to trace the origin of any finding.

---

### 4.3 Auditability

**Purpose**
Every operation that reads, writes, or deletes intelligence data must produce
an immutable, tamper-evident audit record. Audit trails are not logs —
they are architectural contracts required by SOC2, ISO27001, and DORA.

**Architecture**
```
AuditEvent {
    event_id:     str       # UUID
    event_type:   str       # "scan.created", "finding.read", "store.purged"
    actor_id:     str
    tenant_id:    str
    resource_id:  str       # scan_id, finding_id, store_id
    resource_type: str      # "ScanResult", "Finding", "AttackPath"
    timestamp:    datetime
    outcome:      str       # "success" | "failure" | "denied"
    ip_address:   str | None
    session_id:   str | None
    metadata:     dict      # engine-specific context
}

AuditSink (interface)
    → FilesystemAuditSink    (dev/single-tenant)
    → PostgreSQLAuditSink    (enterprise)
    → CloudWatchAuditSink    (AWS)
    → AzureMonitorAuditSink  (Azure)
    → SIEMAuditSink          (enterprise SOC)
```

**Responsibilities**
- `IntelligenceContextProvider.load_latest()` and `load_by_id()` must emit
  `finding.read` events when audit mode is enabled.
- `StoreWriter` must emit `scan.created` on every write.
- The Enterprise API must emit `api.request` on every authenticated call.
- Audit events are append-only; no system component may delete them during
  the retention window.

**Future Implementation**
- TF-2: `AuditEmitter` interface injected into provider and store.
- TF-3: Pluggable `AuditSink` backends.
- TF-4: Tamper-evident audit chain with hash chaining (WORM-compatible).

**Intelligence Engine Integration**
Engines emit `engine.analysis.started` and `engine.analysis.completed` events
including finding counts and guardrail states. These events form the foundation
for SOC2 evidence collection.

---

### 4.4 Versioning

**Purpose**
Every persisted artifact must carry a schema version and an engine version.
Consumers must negotiate versions explicitly. Silent schema upgrades are
forbidden. Every breaking change requires a version bump.

**Architecture**
```
Artifact versioning contract:
  schema_version:   str   # "scan_artifact.v1", "attack_paths.v1"
  artifact_version: str   # Same as schema_version (alias for clarity)
  engine_version:   str   # "venruk/1.2.3"
  min_reader_version: str # Minimum tool version that can read this artifact

Version negotiation:
  StoreReader checks schema_version against SUPPORTED_VERSIONS set.
  If unsupported → raise UnsupportedStoreVersionError (already implemented).
  If deprecated  → emit DeprecationWarning, proceed.
  If future      → raise UnsupportedStoreVersionError with upgrade guidance.
```

**Responsibilities**
- Every new persisted field addition: patch bump (`v1.1`).
- Every field removal or type change: minor bump (`v2`).
- Every cross-artifact structural change: major bump.
- The `SUPPORTED_VERSIONS` set in `_versions.py` must include all versions
  that any deployed tool version may have written.
- Migration utilities must be provided alongside every major version bump.

**Future Implementation**
- TF-2: `engine_version` injected from `venruk.__version__` into all artifacts.
- TF-3: Automatic migration runner in `StoreReader`.
- TF-4: Version compatibility matrix published as machine-readable manifest.

---

### 4.5 Explainability

**Purpose**
Every Intelligence Engine verdict — reachability, risk score, severity, attack
path, architectural decision — must be explainable to a human reviewer. Black-box
verdicts are prohibited in a compliant deployment.

**Architecture**
```
ExplainabilityRecord {
    finding_id:     str
    verdict:        str          # "REACHABLE", "CRITICAL", etc.
    reason:         str          # Human-readable explanation
    evidence:       list[str]    # Code locations, rule references
    confidence:     float        # 0.0–1.0
    model_id:       str | None   # AI model identifier when AI-assisted
    rule_id:        str          # Canonical rule that triggered
    analysis_steps: list[str]    # Ordered reasoning trace
    limitations:    list[str]    # Known limitations of this verdict
}
```

**Responsibilities**
- Every `Finding` must carry an `explain` field (currently optional;
  TF-2 will require it for AI-assisted findings).
- The `AttackPath.explain` field (already implemented) is the model for this.
- `FindingDiagnostics` (GA-3A, already implemented) is the model for
  analysis-step transparency.
- The `RepositoryQueryEngine.diagnostics(id)` must surface explanation records.

**Future Implementation**
- TF-2: `ExplainabilityRecord` promoted to first-class field on `Finding`.
- TF-3: Structured reasoning traces for AI-assisted verdicts.
- TF-4: Explainability report generation (EU AI Act Article 13 compliance).

---

### 4.6 Reproducibility

**Purpose**
Given the same source commit, the same ruleset configuration, and the same
engine version, a scan must produce the same findings. Non-determinism is a
trust failure. Reproducibility enables CI validation and audit replay.

**Architecture**
```
Reproducibility contract:
  1. Deterministic finding IDs: hash(rule_id + file_path + line + snippet)
     (already implemented via fingerprint/UUID determinism — F-ROOT-CAUSE-DEDUP)
  2. Deterministic attack paths: hash(finding_id + path_nodes + edge_types)
     (partially implemented in AttackPath)
  3. Configuration hash: SHA-256 of the active ruleset at scan time
     stored in Provenance.configuration_hash
  4. Reproducibility seed: optional random seed for any probabilistic
     analysis; stored in ScanResult.metadata["reproducibility_seed"]

Replay mechanism (future):
  Given (scan_id, source_commit, configuration_hash, engine_version):
    → check out source_commit
    → restore configuration from configuration_hash
    → run engine_version with reproducibility_seed
    → diff against original ScanResult
    → emit ReproducibilityReport
```

**Future Implementation**
- TF-2: `configuration_hash` field in `ScanResult`.
- TF-3: Replay runner in CI gate.
- TF-4: Reproducibility attestation for regulatory audit packages.

---

### 4.7 Privacy

**Purpose**
Findings may reference source code that contains PII (user data in test
fixtures, hardcoded credentials, personal identifiers in comments). The
platform must provide controls to prevent PII from being persisted, exported,
or transmitted without appropriate consent and governance.

**Architecture**
```
Privacy classification:
  SCAN_ARTIFACT_CLASS = {
    "PUBLIC":      No restriction.
    "INTERNAL":    Requires authentication. No external export.
    "CONFIDENTIAL":Requires encryption at rest. Masked in logs.
    "RESTRICTED":  Requires explicit access grant. Full audit trail.
    "PII":         Requires data minimisation. Automatic redaction.
  }

Privacy controls:
  → Code snippet redaction (configurable per deployment)
  → PII detection before persistence (future)
  → Right-to-erasure handler (GDPR Art. 17): purge by scan_id
  → Data minimisation: store only what is needed for the intelligence query
  → Export filtering: strip PII fields before API responses
```

**Responsibilities**
- The `IntelligenceStore` must support selective field redaction.
- The Enterprise API must never return raw code snippets without
  explicit `include_snippets=true` flag and appropriate access level.
- Scan artifacts must support `purge_by_id(scan_id)` for GDPR erasure.

**Future Implementation**
- TF-2: Privacy classification field on `ScanResult` and `Finding`.
- TF-3: Automatic PII detection in code snippets.
- TF-4: GDPR erasure workflow integrated with `StoreWriter`.

---

### 4.8 Encryption

**Purpose**
Scan artifacts contain sensitive intelligence about codebase vulnerabilities.
At rest and in transit, this data must be encrypted. Key management must be
auditable and rotatable without data loss.

**Architecture**
```
Encryption layers:
  Layer 1 — Transport:
    All API communication over TLS 1.3+.
    mTLS for service-to-service communication in enterprise deployments.

  Layer 2 — Storage:
    Default: OS-level encryption (LUKS, dm-crypt, FileVault).
    Enterprise: AES-256-GCM envelope encryption per scan artifact.
    Key hierarchy:
      Master Key (HSM / KMS) → Data Encryption Key (DEK, per tenant)
                              → Key Encryption Key (KEK, rotatable)

  Layer 3 — Field-level (future):
    Sensitive fields (code snippets, secrets found) encrypted independently.
    Allows: read metadata without decrypting code content.

  Key management:
    → HashiCorp Vault (on-premise)
    → AWS KMS / Azure Key Vault / GCP Cloud KMS
    → Customer-Managed Keys (CMK) for enterprise
    → Key rotation must not require re-scanning
```

**Responsibilities**
- `FilesystemStore` writes must use atomic writes (already implemented: V1-1).
- Future `PostgreSQLStore` and `SupabaseStore` must encrypt JSON columns.
- Key rotation must be supported without downtime.

**Future Implementation**
- TF-2: Encryption metadata fields in `StoreManifest`.
- TF-3: DEK injection into `StoreWriter`.
- TF-4: Customer-managed key (CMK) support.

---

### 4.9 Data Governance

**Purpose**
Data governance defines who owns the data, how long it lives, where it can
travel, who can access it, and what happens when it must be deleted. Without
governance contracts, enterprise procurement and regulatory compliance are
impossible.

**Architecture**
```
DataGovernancePolicy {
    tenant_id:           str
    data_classification: str          # PUBLIC | INTERNAL | CONFIDENTIAL | RESTRICTED
    data_residency:      str          # "eu-west-1" | "us-east-1" | "on-premise"
    retention_days:      int          # 0 = indefinite (requires justification)
    deletion_policy:     str          # "soft" | "hard" | "scrub"
    export_allowed:      bool
    cross_tenant_allowed: bool        # Always False for scan data
    ai_training_allowed: bool         # Consent for AI model training
    legal_hold:          bool         # Suspends retention deletion
}
```

**Responsibilities**
- Every `StoreManifest` must reference an active `DataGovernancePolicy`.
- The `IntelligenceStore` must enforce `retention_days` automatically.
- `cross_tenant_allowed` must default to `False` and require explicit
  override with documented justification.
- `ai_training_allowed` defaults to `False` per GDPR principles.

**Future Implementation**
- TF-2: `DataGovernancePolicy` dataclass in `venruk.trust.governance`.
- TF-3: Policy engine that gates every store operation.
- TF-4: Data residency enforcement in `StoreFactory`.

---

### 4.10 Multi-Tenancy

**Purpose**
A SaaS deployment of Venruk serves multiple organisations. Their scan data,
findings, and intelligence must be strictly isolated. A finding from Tenant A
must never be visible to Tenant B under any circumstances.

**Architecture**
```
Tenancy model:
  Tenant {
    tenant_id:   str     # UUID, globally unique
    name:        str
    plan:        str     # "free" | "team" | "enterprise"
    isolation:   str     # "shared" | "dedicated" | "vnet" | "air-gapped"
  }

Data isolation strategies by deployment tier:
  Shared:    Row-level security (RLS) in PostgreSQL. tenant_id on every row.
  Dedicated: Separate schema per tenant. Separate encryption keys.
  VNet:      Separate cloud account per tenant. Network isolation.
  Air-gapped: On-premise deployment. Physical isolation.

tenant_id propagation:
  Every persisted entity MUST carry tenant_id.
  The StoreFactory MUST inject tenant_id from IdentityContext.
  Queries MUST be scoped to tenant_id at the storage layer.
  The RepositoryQueryEngine MUST never be constructed across tenant boundaries.

Cross-tenant forbidden patterns:
  ❌ SELECT * FROM scans WHERE finding_id = ?           (missing tenant filter)
  ✓  SELECT * FROM scans WHERE tenant_id = ? AND finding_id = ?
```

**Future Implementation**
- TF-2: `tenant_id` field added to `ScanResult`, `Finding`, `ScanManifest`.
- TF-3: `TenantContext` injected into `StoreFactory` and `IntelligenceContextProvider`.
- TF-4: Row-level security (RLS) in PostgreSQL store backend.

---

### 4.11 RBAC

**Purpose**
Not all actors should have equal access to repository intelligence. A developer
should read findings for their own code; a security lead should read all findings;
a compliance officer should read audit trails; an external auditor should access
read-only snapshots.

**Architecture**
```
Role hierarchy:
  VIEWER         → Read own team's findings only
  DEVELOPER      → Read findings for their repositories
  SECURITY_LEAD  → Read all findings, write suppressions
  ADMIN          → Full access to scan management
  COMPLIANCE     → Read audit trails, read-only findings
  SUPER_ADMIN    → Tenant admin (manage users, policies)
  PLATFORM_ADMIN → Platform operator (no tenant data access)

Permission model:
  Permission := (Action, Resource, Scope)
  Action:   read | write | delete | suppress | export | audit
  Resource: finding | scan | attack_path | knowledge_graph | audit_trail
  Scope:    own | team | repository | tenant | platform

RBAC evaluation order:
  1. Tenant isolation check (always first, never skipped)
  2. Role permission check
  3. Resource ownership check (owner field on Finding)
  4. Policy override check (legal hold, suppression)
```

**Responsibilities**
- Every `RepositoryQueryEngine` query must be gated by RBAC.
- The Enterprise API must enforce RBAC on every endpoint.
- RBAC decisions must be recorded in the audit trail.
- Permission denials must be indistinguishable from "not found" to
  prevent information leakage (HTTP 404, not 403).

**Future Implementation**
- TF-2: `RBACContext` interface with permission check methods.
- TF-3: Policy enforcement in `RepositoryQueryEngine`.
- TF-4: OPA (Open Policy Agent) integration for declarative policies.

---

### 4.12 Compliance

**Purpose**
Enterprises deploying Venruk in regulated environments need evidence that the
platform itself is compliant with relevant frameworks. This requires documented
controls mapped to regulatory requirements.

**Architecture**
```
Compliance control registry:
  Control {
    control_id:    str   # "SOC2-CC6.1", "GDPR-Art32", "ISO27001-A.12.3"
    framework:     str   # "SOC2", "ISO27001", "GDPR", "HIPAA"
    description:   str
    pillar:        str   # Maps to a Trust Pillar (e.g., "Encryption")
    status:        str   # "designed" | "implemented" | "tested" | "certified"
    evidence:      list  # Pointers to test files, config, policy docs
  }

Compliance report generation (future):
  ComplianceReporter.generate(framework="SOC2") → ComplianceReport
  Evidence collected from:
    - Audit trail (AuditSink)
    - Test suite results
    - Encryption configuration
    - Access review logs
    - Penetration test results
```

**Future Implementation**
- TF-2: Control registry in `venruk.trust.compliance`.
- TF-3: Automated evidence collection from audit trail.
- TF-4: SOC2 Type II report package generator.

---

### 4.13 Retention

**Purpose**
Scan artifacts are not eternal. Regulatory frameworks define maximum and minimum
retention periods. Business needs define purge schedules. Legal holds suspend
all deletion. The platform must manage the full retention lifecycle automatically.

**Architecture**
```
Retention lifecycle states:
  ACTIVE     → Within retention window. Fully accessible.
  EXPIRING   → Within 30 days of retention deadline. Warning emitted.
  EXPIRED    → Past retention window. Queued for deletion.
  ARCHIVED   → Compressed, tiered to cold storage. Metadata-only access.
  DELETED    → Soft-deleted. Metadata tombstone retained 90 days.
  SCRUBBED   → Hard-deleted. GDPR erasure complete. No trace.
  LEGAL_HOLD → Indefinite retention regardless of policy.

Retention policy sources (priority order):
  1. Legal hold (highest priority — always wins)
  2. Tenant DataGovernancePolicy
  3. Platform default (90 days for free tier, configurable for enterprise)

Retention enforcement:
  → Daily background job scans StoreIndex for expired artifacts.
  → Emits RetentionAuditEvent before deletion.
  → Archives to cold storage tier before hard-deletion.
  → Maintains deletion tombstone for GDPR accountability.
```

**Future Implementation**
- TF-2: `retention_state` field in `ScanManifest`.
- TF-3: Retention lifecycle manager in `venruk.trust.retention`.
- TF-4: Cold storage tiering integration.

---

### 4.14 Integrity

**Purpose**
Scan artifacts must be tamper-evident. If a finding has been altered after
being written — by a compromised process, a storage layer bug, or a malicious
actor — the system must detect and refuse to serve the corrupted artifact.

**Architecture**
```
Integrity model:
  Every persisted artifact carries:
    integrity_hash:    str   # SHA-256 of canonical JSON content
    hash_algorithm:   str   # "sha256" (extensible to sha3-256)
    signed_by:        str | None  # Key ID if signing is active

Integrity verification (read path):
  StoreReader computes hash of loaded content.
  Compares against stored integrity_hash.
  On mismatch → raise StoreCorruptedError (already implemented).
  On match → proceeds to schema version check.

Integrity scope:
  Content hash excludes: integrity_hash itself, created_at, loaded_at.
  Content hash includes: all findings, scores, metadata, scan_id.

Merkle tree (future):
  For very large scans: hash tree over findings list.
  Allows selective verification without loading the full artifact.
```

**Future Implementation**
- TF-2: `integrity_hash` field computed and stored by `StoreWriter`.
- TF-3: Verification in `StoreReader` (currently checks schema; add content hash).
- TF-4: Merkle tree for large artifact verification.

---

### 4.15 Signing

**Purpose**
Integrity hashing prevents accidental corruption. Signing prevents deliberate
tampering. A signed finding can be verified by a downstream consumer (CI gate,
Enterprise API, external auditor) without trusting the intermediary.

**Architecture**
```
Signing model:
  Signer identity:
    → Developer signing: GPG key (git commit model)
    → Service signing: Ed25519 key pair (CI pipeline)
    → Platform signing: PKI certificate (Enterprise)

  Signed artifact envelope:
    Artifact { content, integrity_hash }
        ↓ signed by private key
    SignedArtifact {
      content:          bytes   # Canonical JSON of artifact
      signature:        str     # Base64-encoded signature
      key_id:           str     # Key identifier (not the key itself)
      key_algorithm:    str     # "ed25519" | "rsa-pss-sha256"
      signed_at:        datetime
      signing_service:  str     # "venruk-ci-signer/1.0"
    }

  Verification flow:
    Consumer receives SignedArtifact.
    Fetches public key by key_id from key registry.
    Verifies signature over content.
    On failure → raise SignatureVerificationError.
    On success → proceeds to integrity hash check.
```

**Future Implementation**
- TF-3: Signing service in `venruk.trust.signing`.
- TF-4: Sigstore integration (Rekor transparency log).
- TF-5: Cross-organisation artifact verification (supply chain).

---

### 4.16 Policy

**Purpose**
The Trust Foundation needs a runtime policy layer that can express rules in a
declarative, auditable, and testable form. Hard-coded permission checks cannot
adapt to enterprise requirements without code changes.

**Architecture**
```
Policy model:
  Policy := Rule | RuleSet | PolicyBundle

  Rule {
    rule_id:    str
    name:       str
    condition:  PolicyExpression    # CEL / OPA Rego / JSON Logic
    effect:     "allow" | "deny"
    priority:   int
    applies_to: list[str]   # resource types
  }

Policy evaluation (request time):
  PolicyEngine.evaluate(subject, action, resource, context) → Decision

  Decision {
    allowed:     bool
    rule_id:     str | None   # Which rule decided
    reason:      str
    audit_trail: bool         # Whether to emit audit event
  }

Built-in policies (shipped):
  P001: Tenant isolation (tenant_id must match — never negotiable)
  P002: RBAC minimum (requires authenticated identity)
  P003: Export control (findings classified RESTRICTED cannot be exported)
  P004: AI training consent (ai_training_allowed must be True)
  P005: Retention compliance (expired artifacts may not be served)

Custom policies (enterprise):
  Loaded from tenant-specific policy bundles.
  Evaluated after built-in policies.
  Cannot override P001 (tenant isolation).
```

**Future Implementation**
- TF-2: In-process policy evaluation with CEL expressions.
- TF-3: OPA (Open Policy Agent) sidecar for enterprise.
- TF-4: Policy-as-code versioning and deployment pipeline.

---

### 4.17 AI Governance

**Purpose**
Venruk's Intelligence Engines already produce AI-assisted verdicts (reachability,
risk scores, attack path confidence). The EU AI Act, NIST AI RMF, and ISO 42001
require that high-risk AI systems be transparent, explainable, and subject to
human oversight. Venruk qualifies as a high-risk AI system when its verdicts
gate production deployments.

**Architecture**
```
AI Governance model:
  AIDecisionRecord {
    decision_id:    str
    finding_id:     str
    model_id:       str       # "venruk-reachability-v2" | "gpt-4o-mini"
    model_version:  str
    verdict:        str       # "REACHABLE" | "CRITICAL" | "HIGH_RISK"
    confidence:     float     # 0.0–1.0
    explanation:    str       # Human-readable reasoning
    features_used:  list[str] # Which code features influenced the decision
    training_data_version: str | None
    human_reviewed: bool      # Whether a human confirmed the verdict
    review_actor:   str | None
    review_timestamp: datetime | None
    override_allowed: bool    # Can a human override this verdict?
  }

Human oversight requirement (EU AI Act Article 14):
  Any AI verdict that gates a deployment MUST be overridable by a human.
  Override must be recorded in the audit trail.
  The system must warn when AI confidence < threshold.

Bias monitoring (future):
  Track verdict distribution by: language, framework, team, commit author.
  Detect systematic under/over-alerting for specific groups.
  Emit bias_warning events when distribution anomalies exceed threshold.

Model lifecycle:
  Model registration → Testing → Approval → Deployment → Monitoring → Retirement
  Every model version must be registered before use in production.
  Retired models: findings must be re-evaluated or marked STALE.
```

**Responsibilities**
- `AttackPath.created_by` (already implemented) is the model for `model_id`.
- `AttackPath.confidence` (already implemented) is the model for confidence.
- `AttackPath.explain` (already implemented) is the model for explanation.
- Every AI-assisted finding must carry `ai_status`, `ai_confidence`,
  `ai_reasoning` (fields already exist on `Finding`).
- `analysis_complete` (GA-3A, already implemented) is the model for
  guardrail transparency.

**Future Implementation**
- TF-2: `AIDecisionRecord` dataclass in `venruk.trust.ai_governance`.
- TF-3: Human review workflow in Enterprise API.
- TF-4: EU AI Act Article 13 transparency reports.
- TF-5: Bias detection and monitoring pipeline.


---

## 5. Object Lifecycle

Every object in Venruk follows a lifecycle. The Trust Foundation participates
at every transition marked with **[TF]**.

```
Repository (external — not owned by Venruk)
    ↓
    [TF: Identity] Actor authenticated. Tenant context established.
    ↓
Project (created in Venruk)
    ├── tenant_id assigned
    ├── DataGovernancePolicy attached
    └── RBAC permissions configured
    ↓
    [TF: Provenance, Versioning] Scan initiated. Provenance record created.
    Ruleset configuration hash computed.
    ↓
Scan (ScanResult created by ScanService)
    ├── scan_id (deterministic UUID)
    ├── schema_version, engine_version
    ├── provenance { actor_id, source_commit, configuration_hash }
    ├── tenant_id
    └── integrity_hash (computed by StoreWriter)
    ↓
    [TF: Auditability] scan.created event emitted.
    ↓
Knowledge Graph (in-memory, derived from scan)
    ├── Nodes tagged with provenance.engine_id
    ├── Edges carry confidence scores
    └── [TF: Integrity] Graph hash recorded in ScanResult.metadata
    ↓
    [TF: Explainability, AI Governance]
    Intelligence Engines run. AIDecisionRecords emitted.
    ↓
Finding (emitted by scanners/engines)
    ├── id (deterministic hash of rule+location+snippet)
    ├── provenance.engine_id
    ├── owner (code owner)
    ├── integrity_hash
    └── ai_status, ai_confidence, ai_reasoning (when AI-assisted)
    ↓
Attack Path (emitted by ReachabilityAnalyzer + AttackPathBuilder)
    ├── id (deterministic hash)
    ├── confidence, explain
    ├── created_by (engine version)
    └── [TF: Reproducibility] reproducibility_seed recorded
    ↓
    [TF: Versioning, Integrity] Artifact serialized. Schema version stamped.
    Integrity hash computed. Atomic write performed.
    ↓
Intelligence Store (FilesystemStore / PostgreSQL / Supabase)
    ├── Encrypted at rest (TF: Encryption)
    ├── Tenant-isolated (TF: Multi-Tenancy)
    ├── Retention policy applied (TF: Retention)
    └── [TF: Signing] Optional artifact signing
    ↓
    [TF: RBAC] Access control check on every read.
    ↓
Repository Intelligence (via IntelligenceContextProvider)
    ↓
    [TF: Policy] Policy evaluation on load.
    ↓
RepositoryQueryEngine
    ↓
    [TF: RBAC, Auditability] finding.read events emitted.
    ↓
Dashboard / Enterprise API / AI Copilot / Timeline
    ↓
    [TF: Privacy] PII fields filtered per export policy.
    [TF: Auditability] api.response events emitted.
    ↓
Archive
    ↓
    [TF: Retention] Retention deadline reached.
    Artifact compressed. Moved to cold storage.
    RetentionAuditEvent emitted.
    ↓
Deletion
    ├── Soft-delete: tombstone retained 90 days.
    ├── Hard-delete: GDPR erasure. Tombstone retained 7 years.
    └── [TF: Auditability] deletion.completed event emitted.
```

---

## 6. Trust Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                      CONSUMERS                                       │
│  CLI  ·  Dashboard  ·  AI Copilot  ·  Enterprise API  ·  Timeline  │
└───────────────────────────┬─────────────────────────────────────────┘
                            │
                ┌───────────▼───────────┐
                │    RBAC + Policy       │  [TF: RBAC, Policy]
                │  (every request gated) │
                └───────────┬───────────┘
                            │
                ┌───────────▼───────────┐
                │  Repository Query     │
                │       Engine          │  Indexes, DTOs, Filters
                └───────────┬───────────┘
                            │
                ┌───────────▼───────────┐
                │  Intelligence Context │
                │  Provider + Context   │  [TF: Auditability: load events]
                └───────────┬───────────┘
                            │
          ┌─────────────────┼─────────────────┐
          ▼                 ▼                 ▼
  ┌───────────────┐  ┌─────────────┐  ┌────────────────┐
  │ Knowledge     │  │ Reachability│  │  Intelligence  │
  │   Graph       │  │  + Attack   │  │     Store      │
  │               │  │   Paths     │  │ (Filesystem /  │
  └───────┬───────┘  └──────┬──────┘  │  PostgreSQL /  │
          │                 │         │   Supabase)    │
          └────────┬────────┘         └───────┬────────┘
                   │                          │
         ┌─────────▼──────────────────────────▼─────────┐
         │                                               │
         │          ██ TRUST FOUNDATION ██               │
         │                                               │
         │  Identity      Provenance    Auditability      │
         │  Versioning    Explainability Reproducibility  │
         │  Privacy       Encryption    Data Governance   │
         │  Multi-Tenancy RBAC          Compliance        │
         │  Retention     Integrity     Signing           │
         │  Policy        AI Governance                   │
         │                                               │
         └───────────────────────┬───────────────────────┘
                                 │
         ┌───────────────────────▼───────────────────────┐
         │                    STORAGE                     │
         │                                               │
         │  Filesystem · PostgreSQL · Supabase · S3       │
         │  Azure Blob · GCS · Customer Cloud · Air-gap   │
         └───────────────────────────────────────────────┘
```

---

## 7. Architectural Rules

These rules are **mandatory** for all future Venruk components. Any component
that violates these rules must be flagged as a compliance blocker before merge.

### 7.1 Persisted Entity Rules

Every persisted entity MUST carry:

| Field | Type | Rule |
|-------|------|------|
| `id` | `str` | Deterministic (hash-based). Never random UUID for reproducibility. |
| `schema_version` | `str` | Must match a value in the SUPPORTED_VERSIONS registry. |
| `engine_version` | `str` | Semver of the Venruk release that created it. |
| `created_at` | `datetime` | UTC ISO-8601. Required. Never null. |
| `provenance` | `Provenance` | Full chain of custody. Required for audit. |
| `owner` | `str \| None` | Code or data owner. May be None for anonymous. |
| `tenant_id` | `str` | Required for multi-tenant deployments. `"default"` for single-tenant. |
| `integrity_hash` | `str` | SHA-256 of canonical content. Computed by StoreWriter. |

### 7.2 Intelligence Engine Rules

Every Intelligence Engine MUST:

- Accept an optional `identity_context` parameter.
- Emit a `Provenance` record alongside all output.
- Emit `engine.analysis.started` and `engine.analysis.completed` audit events
  when an `AuditEmitter` is available.
- Record guardrail states in analysis output (GA-3A model).
- Never emit a verdict without an explanation (`explain` field).
- Record the engine version in every emitted artifact (`created_by` field).
- Be deterministic given the same inputs and configuration (reproducibility).

### 7.3 API Rules

Every API endpoint MUST:

- Require authenticated identity (no anonymous endpoints in production).
- Scope queries to `tenant_id` at the storage layer.
- Evaluate RBAC before returning any result.
- Return 404 (not 403) when access is denied (information leakage prevention).
- Emit an `api.request` audit event on every authenticated call.
- Never return raw code snippets without explicit `include_snippets` consent.
- Carry `X-Request-Id` header for distributed tracing.

### 7.4 Store Rules

Every IntelligenceStore backend MUST:

- Implement `tenant_id` isolation at the query layer.
- Support the `purge_scan(scan_id)` operation for GDPR erasure.
- Compute and verify `integrity_hash` on every read.
- Apply `DataGovernancePolicy` before returning artifacts.
- Use atomic writes (already implemented: V1-1, V1-2).
- Encrypt at rest (by default in all deployment modes above development).

### 7.5 Query Engine Rules

The `RepositoryQueryEngine` MUST:

- Never be constructed with data from multiple tenants.
- Always be constructed from a single `IntelligenceContext`.
- Emit `finding.read` audit events when `AUDIT_MODE` is enabled.
- Evaluate policy before returning any `FindingResult`.
- Never expose `tenant_id` in public DTOs (internal implementation detail).

### 7.6 Forbidden Patterns

The following patterns are architecturally forbidden:

```python
# FORBIDDEN: Direct JSON file access from consumers
with open(".venruk/store/scans/scan-001/scan_artifact.json") as f: ...

# FORBIDDEN: Cross-tenant query
findings = store.list_findings()  # No tenant_id filter

# FORBIDDEN: Silent permission failure
if not rbac.can_read(finding_id):
    return []  # Must raise, not silently return empty

# FORBIDDEN: Raw dict return from query engine
engine.find_findings()  # Must return list[FindingResult], never list[dict]

# FORBIDDEN: Non-deterministic finding ID
Finding(id=str(uuid.uuid4()), ...)  # Must use deterministic hash

# FORBIDDEN: Unversioned schema write
json.dump({"findings": [...]}, f)  # Must include schema_version

# FORBIDDEN: Missing integrity hash on write
store.write(artifact)  # StoreWriter must compute integrity_hash automatically
```

---

## 8. Enterprise Regulatory Readiness

### 8.1 GDPR (EU General Data Protection Regulation)

**Relevant to Venruk because:** Scan artifacts may contain PII in code snippets,
test fixtures, and configuration files.

| GDPR Requirement | Trust Pillar | Architectural Response |
|-----------------|--------------|----------------------|
| Art. 5: Data minimisation | Privacy | Store only intelligence, not raw source. Snippets opt-in. |
| Art. 17: Right to erasure | Retention | `purge_scan(scan_id)` erases all data for a scan. |
| Art. 25: Privacy by design | Privacy, Encryption | Privacy classification on every artifact. Encryption by default. |
| Art. 30: Records of processing | Auditability | Audit trail records all processing activities. |
| Art. 32: Security of processing | Encryption, Integrity | AES-256-GCM at rest. SHA-256 integrity. TLS in transit. |
| Art. 33: Breach notification (72h) | Auditability, Integrity | Integrity alerts enable rapid breach detection. |

### 8.2 SOC2 Type II

**Relevant to Venruk because:** Enterprise SaaS customers require SOC2 before procurement.

| SOC2 Trust Service Criterion | Trust Pillar | Implementation |
|------------------------------|--------------|----------------|
| CC6.1: Logical access | RBAC, Identity | Role-based access with audit trail |
| CC6.2: Authentication | Identity | OIDC/SAML, MFA requirement |
| CC6.3: Authorization | RBAC, Policy | Least-privilege, policy engine |
| CC7.2: Anomaly detection | Auditability | Audit event analysis |
| CC8.1: Change management | Versioning, Integrity | Schema versioning, integrity hashing |
| A1.1: Availability monitoring | Auditability | Health audit events |
| C1.1: Confidentiality | Privacy, Encryption | Classification + encryption |

### 8.3 ISO 27001 / ISO 27002

| Control | Pillar | Coverage |
|---------|--------|----------|
| A.9: Access control | RBAC, Identity | Role hierarchy, authentication |
| A.10: Cryptography | Encryption, Signing | AES-256, Ed25519, TLS |
| A.12: Operations security | Auditability, Integrity | Audit trail, integrity checks |
| A.12.3: Backups | Retention, Data Governance | Tiered retention with archive |
| A.16: Incident management | Auditability | Tamper-evident audit events |
| A.18: Compliance | Compliance pillar | Control registry, evidence collection |

### 8.4 CRA (EU Cyber Resilience Act)

**Relevant to Venruk because:** Venruk is a software tool used in development pipelines.
As a "software with digital elements," it must meet CRA requirements.

| CRA Requirement | Pillar | Implementation |
|-----------------|--------|----------------|
| Art. 10: Secure by design | Integrity, Encryption | Default-secure configuration |
| Art. 13: Vulnerability handling | Provenance, Versioning | SBOM, engine version tracking |
| Art. 14: Reporting obligations | Auditability | Incident audit events |

### 8.5 NIS2 (EU Network and Information Systems Directive 2)

Organizations using Venruk in critical infrastructure sectors must comply with NIS2.
The Trust Foundation provides:
- Incident detection (Integrity alerts, Auditability events)
- Incident reporting (Audit trail export)
- Supply chain security (Signing, Provenance)

### 8.6 DORA (EU Digital Operational Resilience Act)

Relevant for financial sector deployments:
- ICT risk management: Auditability, Integrity, Versioning
- Incident reporting: Audit trail with tamper-evident events
- Resilience testing: Reproducibility (replay scans to verify)

### 8.7 PCI-DSS

| Requirement | Pillar | Coverage |
|-------------|--------|----------|
| Req 7: Restrict access | RBAC, Identity | Role-based, least privilege |
| Req 8: Identify users | Identity, Auditability | Actor ID on all events |
| Req 10: Track/monitor | Auditability | Immutable audit trail |
| Req 12: Security policy | Policy, Compliance | Policy engine, control registry |

### 8.8 HIPAA

For healthcare sector deployments where scan artifacts may include PHI references:
- Security Rule: Encryption (§164.312(a)(2)(iv)), Audit controls (§164.312(b))
- Privacy Rule: Data minimisation (Privacy pillar), Access controls (RBAC)

### 8.9 FedRAMP

For US federal deployments:
- FedRAMP High requires: FIPS 140-3 validated cryptography, continuous monitoring,
  data residency in FedRAMP-authorized regions.
- Trust Foundation provides the architecture; FedRAMP authorization requires
  additional operational controls (pen testing, ConMon, POA&M).

---

## 9. Cloud Deployment Architecture

The Trust Foundation must function identically across all deployment modes.
The `StoreFactory` backend registry is the primary extension point.

```
Deployment Mode      Backend              Trust Adjustments
─────────────────    ─────────────────    ──────────────────────────────────
Developer local      FilesystemStore      AUDIT_MODE=off, encryption optional
CI/CD single-repo    FilesystemStore      AUDIT_MODE=warn, encryption optional
Single-tenant SaaS   PostgreSQLStore      Full encryption, audit enabled
Multi-tenant SaaS    PostgreSQLStore      RLS enforced, per-tenant DEK
Enterprise on-prem   PostgreSQLStore      CMK, internal SIEM, air-gap option
Enterprise cloud     S3 / Azure / GCS     Object-level encryption, VNet
Air-gapped           FilesystemStore      No external dependencies, local KMS
Customer cloud       CustomerStore        Customer-managed keys, VPC
```

### 9.1 Storage Backend Contract

Every backend must implement:

```python
class IntelligenceStore(ABC):
    # Already defined — GA-4B
    def save_scan(scan: ScanResult) -> None: ...
    def load_scan(scan_id: str) -> ScanResult: ...
    def has_scan(scan_id: str) -> bool: ...
    def latest_scan() -> ScanResult | None: ...
    def list_scans() -> list[ScanManifest]: ...
    def read_index() -> StoreIndex | None: ...

    # TF-2 additions (not yet implemented)
    def purge_scan(scan_id: str, actor_id: str) -> None: ...
    def list_scans_by_tenant(tenant_id: str) -> list[ScanManifest]: ...
    def apply_retention_policy(policy: DataGovernancePolicy) -> int: ...
```

### 9.2 Data Residency

Data residency requires that scan artifacts never leave the customer's designated
geographic region. The `StoreFactory` must enforce residency constraints:

```
StoreFactory.create(
    project_root=...,
    backend="postgresql",
    region="eu-west-1",           # Enforced by backend
    residency_constraint="EU",    # Reject backends outside EU
)
```

---

## 10. Package Layout (Future)

The Trust Foundation will occupy the `venruk.trust` namespace. No code exists
here today; this layout defines where future TF-2 through TF-N work belongs.

```
src/venruk/trust/
    __init__.py              # Public trust API
    _identity.py             # IdentityContext, IdentityProvider
    _provenance.py           # Provenance, ProvenanceBuilder
    _audit.py                # AuditEvent, AuditEmitter, AuditSink ABC
    _audit_sinks/
        _filesystem.py       # FilesystemAuditSink
        _postgresql.py       # PostgreSQLAuditSink (TF-3)
        _siem.py             # SIEMAuditSink (TF-4)
    _versioning.py           # VersionRegistry, VersionNegotiator
    _explainability.py       # ExplainabilityRecord, ExplainabilityBuilder
    _reproducibility.py      # ReproducibilityRecord, ReplayRunner
    _privacy.py              # PrivacyClassification, Redactor
    _encryption.py           # EncryptionContext, KeyProvider ABC
    _governance.py           # DataGovernancePolicy, PolicyRegistry
    _tenancy.py              # TenantContext, TenantIsolationGuard
    _rbac.py                 # Role, Permission, RBACContext
    _compliance.py           # ComplianceControl, ComplianceReporter
    _retention.py            # RetentionPolicy, RetentionLifecycleManager
    _integrity.py            # IntegrityRecord, IntegrityVerifier
    _signing.py              # SigningContext, SignatureVerifier
    _policy.py               # Policy, PolicyEngine, PolicyBundle
    _ai_governance.py        # AIDecisionRecord, ModelRegistry, BiasMonitor
    exceptions.py            # TrustError, IdentityError, PolicyDeniedError, ...
```

---

## 11. Integration Strategy for Intelligence Engines

Every Intelligence Engine must integrate with the Trust Foundation at the
following injection points. This is the permanent integration contract.

### 11.1 Constructor Injection

```python
class ReachabilityAnalyzer:
    def __init__(
        self,
        graph: KnowledgeGraph,
        config: ReachabilityConfig,
        # Trust Foundation injection points (all optional for backward compat):
        identity_context: IdentityContext | None = None,
        audit_emitter: AuditEmitter | None = None,
        policy_engine: PolicyEngine | None = None,
    ) -> None: ...
```

### 11.2 Required Audit Events

| Engine | Event | When |
|--------|-------|------|
| ScanService | `scan.started` | Before first scanner runs |
| ScanService | `scan.completed` | After all scanners finish |
| ReachabilityAnalyzer | `engine.reachability.started` | Before BFS |
| ReachabilityAnalyzer | `engine.reachability.completed` | After analysis |
| AttackPathBuilder | `engine.attack_path.built` | Per path |
| StoreWriter | `store.scan.written` | After atomic write |
| IntelligenceContextProvider | `context.loaded` | On every load |
| RepositoryQueryEngine | `query.finding.read` | Per finding (sampling OK) |
| Enterprise API | `api.request` | Every authenticated request |

### 11.3 Provenance Propagation

```
ScanService creates Provenance(actor_id, engine_version, source_commit)
    ↓ injected into ScanResult
    ↓ carried through StoreWriter
    ↓ preserved in FilesystemStore
    ↓ surfaced by IntelligenceContextProvider
    ↓ exposed by RepositoryQueryEngine.provenance(finding_id)
    ↓ returned in Enterprise API response
```

---

## 12. Phased Implementation Roadmap

### TF-1 (Current) — Architecture Contract
- This document.
- No code changes.
- Establishes the permanent contract that all future work follows.

### TF-2 — Foundation Fields (V1.x)
**Goal:** Every persisted entity carries the minimum required Trust fields.
- Add `tenant_id`, `engine_version`, `integrity_hash` to `ScanResult` schema.
- Add `Provenance` dataclass to `ScanResult` (promote from metadata).
- Add `integrity_hash` computation to `StoreWriter`.
- Add `integrity_hash` verification to `StoreReader`.
- Add `AuditEmitter` interface with `FilesystemAuditSink` default.
- Add `scan.created`, `context.loaded` audit events.
- Add `configuration_hash` to `ScanResult`.
- Backward compatible: all new fields default to safe values for old artifacts.

### TF-3 — Identity and Access (V2.0)
**Goal:** Every operation is authenticated and access-controlled.
- Implement `IdentityContext` with service account support.
- Implement `RBACContext` with Role, Permission, Scope model.
- Add RBAC enforcement to `RepositoryQueryEngine`.
- Add RBAC enforcement to Enterprise API.
- Add `IdentityContext` injection to `StoreFactory`.
- Implement OIDC integration for enterprise SSO.
- Implement `DataGovernancePolicy` enforcement in `IntelligenceStore`.

### TF-4 — Encryption and Key Management (V2.x)
**Goal:** All data encrypted at rest with customer-managed key support.
- Implement `EncryptionContext` with DEK/KEK hierarchy.
- Add envelope encryption to `FilesystemStore` and `PostgreSQLStore`.
- Implement key rotation without data loss.
- Integrate AWS KMS / Azure Key Vault / HashiCorp Vault.
- Implement `purge_scan(scan_id)` for GDPR erasure.
- Implement `RetentionLifecycleManager` with cold storage tiering.

### TF-5 — Multi-Tenancy and Compliance (V3.0)
**Goal:** SaaS-ready multi-tenant deployment with regulatory evidence.
- Implement `TenantContext` and `TenantIsolationGuard`.
- Row-level security (RLS) in `PostgreSQLStore`.
- Per-tenant `DataGovernancePolicy` enforcement.
- Implement `ComplianceReporter` with SOC2 and ISO27001 evidence packages.
- Implement signing with Ed25519 + Sigstore Rekor.
- EU AI Act transparency report generator.

### TF-6 — AI Governance and Bias Monitoring (V3.x)
**Goal:** Every AI-assisted verdict is governed, explainable, and monitored.
- Implement `AIDecisionRecord` and `ModelRegistry`.
- Implement human review workflow in Enterprise API.
- Implement bias detection pipeline.
- Implement model lifecycle management (registration → approval → retirement).
- EU AI Act Article 13 transparency reports.

---

## 13. Compatibility Assessment

### 13.1 Current State vs. Trust Foundation Requirements

| Requirement | Status | Gap |
|-------------|--------|-----|
| Deterministic Finding IDs | ✅ Implemented (F-ROOT-CAUSE-DEDUP) | None |
| Schema versioning | ✅ Implemented (GA-4B, `_versions.py`) | Add `engine_version` |
| Atomic writes | ✅ Implemented (V1-1, V1-2) | None |
| Integrity checks (schema) | ✅ Implemented (`StoreReader`) | Add content hash |
| Attack path explain | ✅ Implemented (GA-1) | None |
| Analysis complete flag | ✅ Implemented (GA-3A) | None |
| Guardrail transparency | ✅ Implemented (GA-3A) | None |
| AI status fields on Finding | ✅ Defined (`ai_status`, `ai_confidence`) | Not all engines populate |
| Owner field on Finding | ✅ Defined | Not all scanners populate |
| `tenant_id` on artifacts | ❌ Not yet present | TF-2 |
| `engine_version` on artifacts | ❌ Not yet present | TF-2 |
| Audit events | ❌ Not implemented | TF-2 |
| Provenance as first-class field | ❌ In metadata only | TF-2 |
| Integrity hash on content | ❌ Schema check only | TF-2 |
| RBAC enforcement | ❌ Not implemented | TF-3 |
| Encryption at rest | ❌ Not implemented | TF-4 |
| Multi-tenancy | ❌ Not implemented | TF-5 |
| GDPR erasure | ❌ Not implemented | TF-4 |

### 13.2 Zero Breakage Guarantee for TF-2

TF-2 additions are all backward compatible:
- New fields default to safe values (`tenant_id = "default"`, `engine_version = "unknown"`).
- Old artifacts without new fields are accepted with defaults.
- The `SUPPORTED_VERSIONS` registry remains backward compatible.
- No existing test may fail as a result of TF-2 changes.

---

## 14. Open Questions

The following questions require decisions before TF-2 implementation begins.
They are recorded here for transparency.

| # | Question | Impact | Recommended Answer |
|---|----------|--------|-------------------|
| OQ-1 | Should `tenant_id` be a required field at construction time or inferred from context? | Affects `ScanResult` constructor signature | Inferred from `IdentityContext`; defaults to `"default"` |
| OQ-2 | Should the `AuditEmitter` be a global singleton or injected? | Affects testability | Injected; global singleton in production via factory |
| OQ-3 | Should integrity hashing use SHA-256 or SHA-3-256? | Crypto agility | SHA-256 now; algorithm stored in field for future agility |
| OQ-4 | Should `DataGovernancePolicy` be per-scan or per-project? | Granularity vs. simplicity | Per-project (attached to project, inherited by all scans) |
| OQ-5 | Should signing be mandatory for enterprise tier or optional? | Customer friction vs. supply chain security | Optional by default; mandatory for DORA/FedRAMP profiles |
| OQ-6 | Should `ai_training_allowed` default to True or False? | GDPR, contractual | Always False (opt-in only) |
| OQ-7 | Should RBAC denials be audit-logged even when 404 is returned? | Privacy vs. security monitoring | Yes — security monitoring value outweighs privacy risk |

---

## Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-06-25 | Principal Architect | Initial architecture RFC |

---

*This document is a living architecture RFC. It will be updated as implementation
progresses through TF-2 and beyond. All deviations require a superseding RFC.*
