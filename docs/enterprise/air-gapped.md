# Air-gapped deployment — ES10 / ENT-SG-5

For regulated environments without outbound internet:

| Component | Air-gapped path |
|---|---|
| Scanning | CLI + local OSS runners only |
| Store | Filesystem or on-prem Postgres |
| Dashboard | Self-hosted; no CDN dependencies |
| Copilot | Local Ollama; disable cloud providers in `.venruk.yml` |
| Updates | Offline wheel bundle + signed SBOM |

```yaml
ai:
  enabled: true
  provider: ollama
  ollama_host: http://localhost:11434
```

Verify: `venruk scan .` and `venruk dashboard serve` with no egress firewall rules.
