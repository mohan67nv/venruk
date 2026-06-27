# OSS Runners Design — ES4 (MRP-03)

**Status:** Design (implementation MRP-04)  
**ADR:** [ADR-011 OSS Integration Hub](../adr/ADR-011-oss-integration-hub.md)

## CLI contract

```bash
venruk scan . --with semgrep,trivy,gitleaks
```

## Runner interface (planned)

```python
class OSSRunner(Protocol):
    name: str
    def available(self) -> bool: ...
    def run(self, root: Path, config: dict) -> Path: ...  # returns report path
```

## Runners

| Runner | Binary | Output | Merge via |
|---|---|---|---|
| SemgrepRunner | `semgrep` | JSON | ExternalScannerPlugin |
| TrivyRunner | `trivy fs` | JSON | ExternalScannerPlugin |
| GitleaksRunner | `gitleaks detect` | JSON/SARIF | ExternalScannerPlugin |

Reports land in `.venruk-reports/` for ingestion by `ExternalScannerPlugin`.

## Failure policy

Non-zero exit from OSS tool → warning + continue (native findings always emitted).

## MRP-04 deliverables

- `src/venruk/scanners/external/runners/` implementations
- CLI flag wiring in scan command
- Composed benchmark in PQP-2 P2-S5
