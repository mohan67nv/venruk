# Compose with Trivy — container & registry scanning

**MRP-10 / ENT ES6**

Venruk does not ship a standalone container scanner. Organization+ deployments **compose** Aqua Trivy:

```yaml
# excerpt — add to CI alongside venruk scan
- name: Trivy image scan
  run: trivy image --format sarif -o trivy.sarif $IMAGE
- name: Import SARIF
  run: venruk scan import-sarif trivy.sarif
```

Imported findings flow through the same policy engine and dashboard as native SAST.

Cross-ref: `docs/enterprise/compose-with-codeql.md`, SARIF normalizer (MRP-07).
