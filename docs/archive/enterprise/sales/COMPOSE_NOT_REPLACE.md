# Compose Not Replace

Venruk is designed to **compose** with existing security investments, not rip them out.

| Customer asset | Venruk role |
|---|---|
| CodeQL / GHAS SARIF | Ingest + dedupe + governance overlay |
| Semgrep JSON | Ingest via external scanner |
| Trivy / Grype | Ingest + SBOM correlation |
| SonarQube SARIF | Normalize to canonical findings |

**Talk track:** "Keep your scanners. Venruk unifies results, adds reachability, governance, and review workflow."

See `docs/enterprise/compose-with-codeql.md` for a CodeQL walkthrough.
