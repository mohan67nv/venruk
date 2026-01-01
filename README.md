<p align="center">
  <img src="docs/assets/logo.png" alt="CodeCTO Logo" width="200" />
  <br/>
  <strong>🛡️ CodeCTO — CTO-in-a-Box</strong>
  <br/>
  <em>The ultimate lightweight, modular, developer-first code auditing platform.</em>
</p>

<p align="center">
  <a href="https://github.com/codecto/codecto/actions"><img src="https://img.shields.io/github/actions/workflow/status/codecto/codecto/ci.yml?style=flat-square" alt="CI"></a>
  <a href="https://pypi.org/project/codecto/"><img src="https://img.shields.io/pypi/v/codecto?style=flat-square" alt="PyPI"></a>
  <a href="https://pypi.org/project/codecto/"><img src="https://img.shields.io/pypi/pyversions/codecto?style=flat-square" alt="Python"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache%202.0-blue?style=flat-square" alt="License"></a>
</p>

---

## What is CodeCTO?

CodeCTO is a **unified code auditing platform** that acts as your CTO-in-a-Box. One CLI. One config. One report. Multiple scanning engines.

It identifies **security issues, architecture flaws, bad practices, performance problems, technical debt, configuration mistakes, secrets exposure, dependency risks, and compliance violations** — all before code reaches production.

### Why CodeCTO?

| Problem | CodeCTO Solution |
|:---|:---|
| 🔧 **Tool Fatigue** — Managing 10+ security scanners | **One CLI** with unified output |
| 🚨 **Alert Fatigue** — 40%+ false positives | **Confidence scoring** + AI triage |
| 🐢 **Slow Scans** — Minutes of CI blocking | **Incremental scanning** in <10 seconds |
| 📊 **No Single Metric** — Hard to explain risk | **CTO Score** (0–100) with letter grades |
| 🔧 **Detection-Only** — Tools find but don't fix | **AI-powered remediation** + PR generation |

---

## Quick Start

### Installation

```bash
# Install with uv (recommended)
uv pip install codecto

# Or with pip
pip install codecto
```

### First Scan

```bash
# Quick scan (secrets + quality + SAST + dependencies)
codecto scan

# Scan specific modules
codecto scan --secrets
codecto scan --sast
codecto scan --quality
codecto scan --dependencies

# Use profiles
codecto scan --profile developer    # Fast daily scan
codecto scan --profile security     # Deep security scan
codecto scan --profile devops       # Infrastructure scan

# Scan only changed files
codecto scan --changed
```

### Initialize Config

```bash
codecto init
```

Creates `.codecto.yml` with sensible defaults.

---

## Scanning Capabilities

| Module | What It Scans | Status |
|:---|:---|:---|
| 🔑 **Secrets** | API keys, tokens, credentials, SSH keys | ✅ MVP |
| 🛡️ **SAST** | SQL injection, XSS, SSRF, OWASP Top 10 | ✅ MVP |
| 📊 **Quality** | Complexity, dead code, duplication | ✅ MVP |
| 📦 **Dependencies** | CVEs, licenses, abandoned packages | ✅ MVP |
| 🏗️ **Architecture** | Coupling, SOLID violations, circular deps | ✅ MVP |
| ⚙️ **Configuration** | .env, YAML, insecure defaults | 🔜 v2 |
| 🐳 **Docker** | Dockerfile best practices, base images | 🔜 v3 |
| ☸️ **Kubernetes** | RBAC, pod security, network policies | 🔜 v3 |
| 🏔️ **Terraform** | IaC misconfigurations, compliance | 🔜 v3 |
| ☁️ **Cloud** | AWS/GCP/Azure posture checks | 🔜 v3 |

---

## CTO Score

CodeCTO generates a unified **CTO Score** (0–100) with letter grades:

```
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃              📊 CTO Score: 82/100 (A)         ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

┌─────────────┬───────┬───────┐
│ Category    │ Score │ Grade │
├─────────────┼───────┼───────┤
│ Security    │ 78    │ B     │
│ Quality     │ 85    │ A     │
│ Maintain.   │ 88    │ A     │
│ Architecture│ 80    │ B     │
│ Compliance  │ 75    │ B     │
└─────────────┴───────┴───────┘
```

---

## Configuration

Create `.codecto.yml` in your project root:

```yaml
# .codecto.yml
version: "1"

scan:
  default_profile: developer
  exclude:
    - "node_modules/"
    - ".venv/"
    - "*.min.js"

secrets:
  enabled: true
  allow_patterns:
    - "EXAMPLE_*"

quality:
  complexity_threshold: 15
  max_function_length: 50
  max_file_length: 500

sast:
  severity_threshold: medium

dependencies:
  check_licenses: true
  allowed_licenses:
    - MIT
    - Apache-2.0
    - BSD-3-Clause
```

---

## CI/CD Integration

### GitHub Actions

```yaml
- uses: codecto/action@v1
  with:
    profile: security
    fail-on: critical
```

### Pre-Commit Hook

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/codecto/codecto
    rev: v0.1.0
    hooks:
      - id: codecto
        args: [scan, --secrets, --block-critical]
```

---

## Development

```bash
# Clone the repository
git clone https://github.com/codecto/codecto.git
cd codecto

# Create virtual environment
uv venv codeCTO-env --python 3.12
source codeCTO-env/bin/activate

# Install in development mode
uv pip install -e ".[dev]"

# Run tests
pytest

# Lint & format
ruff check src/ tests/
ruff format src/ tests/

# Type check
mypy src/codecto
```

---

## Architecture

```
codecto scan → Discovery → Orchestrator → [Plugin 1, Plugin 2, ...] → Scoring → Report
```

- **Discovery**: Auto-detects language, framework, package manager
- **Orchestrator**: Coordinates parallel scan execution
- **Plugins**: Each scanner is a self-contained plugin
- **Scoring**: Weighted multi-dimensional scoring engine
- **Report**: Unified output in SARIF, JSON, HTML, or Markdown

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## License

Apache License 2.0 — see [LICENSE](LICENSE) for details.
