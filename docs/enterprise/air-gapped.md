# Air-gapped deployment — ES10 / ENT-SG-5

For regulated environments without outbound internet:

| Component | Air-gapped path |
|---|---|
| Scanning | CLI + local OSS runners only |
| Store | Filesystem or on-prem Postgres |
| Dashboard | Self-hosted; no CDN dependencies |
| Copilot | Local Ollama; disable cloud providers in `.venruk.yml` |
| Updates | Offline air-gap bundle (`scripts/release/build_airgap_bundle.sh`) + signed SBOM |

```yaml
ai:
  enabled: true
  provider: ollama
  ollama_host: http://localhost:11434
```

Build and verify the offline ops bundle:

```bash
./scripts/release/build_airgap_bundle.sh dist/airgap
tar -xzf dist/airgap/venruk-airgap-bundle.tar.gz -C /tmp
./scripts/release/verify_airgap_bundle.sh /tmp/venruk-airgap
```

Verify runtime: `venruk scan .` and `venruk dashboard serve` with no egress firewall rules.
