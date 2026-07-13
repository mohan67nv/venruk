# Data Processing Agreement (DPA) — Venruk SaaS template

**Version:** 1.0 (P6-6 draft for privacy officer review)  
**Status:** Template — legal review required before customer signature

## 1. Parties

- **Controller:** Customer entity named in Order Form  
- **Processor:** Venruk (or authorized subprocessors listed in Annex B)

## 2. Subject matter and duration

Processing of repository metadata, scan artifacts, intelligence snapshots, and audit logs for the term of the subscription.

## 3. Nature and purpose

Security and engineering intelligence analysis; fleet governance; compliance reporting.

## 4. Categories of data subjects

Customer employees and contractors with repository access reflected in scanned code metadata.

## 5. Personal data categories

- Source file paths and snippets (when enabled)
- Git commit metadata (author email when present in repo history)
- SSO subject identifiers (tenant-bound)

## 6. Data residency

| Region | Cell | Residency bucket |
|---|---|---|
| US default | `us-east-1` | `us` |
| EU | `eu-west-1` | `eu` |
| APAC | `ap-southeast-1` | `apac` |
| Private | `on-prem` | per contract |

EU tenants are provisioned via `SaaSControlPlane.provision_eu()` — data does not leave the EU cell.

## 7. Security measures

- Tenant isolation (`TenantIsolationGuard`, store routing)
- Encryption at rest (AES-256-GCM — FND2)
- RBAC + OIDC SSO
- Audit trail (`audit.jsonl`, GDPR export endpoints)

## 8. Subprocessors

Listed in Annex B; 30-day notice for material changes.

## 9. Data subject rights

- **Access/export:** `GET /api/v1/admin/gdpr/export`
- **Erasure:** `POST /api/v1/admin/gdpr/purge`, `venruk trust purge-scan`, bulk purge API
- **Scale qualification:** 10k scan purge benchmark (`p6-6-gdpr-erasure-benchmark.json`)

## 10. Breach notification

Processor notifies Controller without undue delay and within 72 hours of becoming aware of a personal data breach.

## 11. Deletion on termination

All tenant store partitions and SaaS registry entries deleted within 30 days of contract end, with erasure audit event.

## Annex A — Technical measures

See [PRIVATE_CELL_DEPLOYMENT.md](PRIVATE_CELL_DEPLOYMENT.md), [TRUST_CENTER.md](TRUST_CENTER.md).

## Annex B — Subprocessors

| Subprocessor | Purpose | Region |
|---|---|---|
| Cloud host (customer-selected) | Compute/storage | Per cell |
| OIDC IdP (customer or Venruk) | Authentication | Per cell |
