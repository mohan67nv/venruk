# Trivy Compose — Infrastructure Scanning Gaps

**Sprint:** NE-6 (`CC-INFRA-*`)  
**Audience:** DevOps / Security engineers composing Venruk with external scanners

Venruk native infra rules cover Dockerfile, Kubernetes manifest, Terraform, and web header configuration patterns under the unified `CC-INFRA-*` namespace. **Container image CVEs, registry secrets, and OS package vulnerabilities** are delegated to Aqua Trivy in compose mode.

---

## What native CC-INFRA covers

| Surface | Rules | Scanner |
|---|---|---|
| Docker build | CC-INFRA-001…005 | `docker` |
| Kubernetes | CC-INFRA-006…010, 018 | `kubernetes` |
| Terraform | CC-INFRA-011…015 | `terraform` |
| Web headers (nginx/conf) | CC-INFRA-016…017 | `config_audit` |

---

## What Trivy covers (compose)

| Gap | Trivy command | Import |
|---|---|---|
| Image CVEs | `trivy image --format sarif -o trivy.sarif $IMAGE` | `venruk scan import-sarif trivy.sarif` |
| IaC misconfigs (extended) | `trivy config --format sarif -o trivy-iac.sarif .` | same import path |
| Filesystem secrets | `trivy fs --scanners secret .` | SARIF import |

---

## CI template

```yaml
- name: Venruk native infra scan
  run: venruk scan --scanners docker,kubernetes,terraform,config_audit .

- name: Trivy image scan (compose gap)
  run: trivy image --format sarif -o trivy.sarif $IMAGE

- name: Import Trivy SARIF
  run: venruk scan import-sarif trivy.sarif
```

Imported findings dedupe with native `CC-INFRA-*` via the policy engine. Prefer native rules for build-time Dockerfile/K8s/TF patterns; use Trivy for CVE depth and registry scanning.

**See also:** [compose-with-trivy.md](compose-with-trivy.md), [compose-with-codeql.md](compose-with-codeql.md).
