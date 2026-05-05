# Getting Started with Venruk

Welcome to **Venruk**—your CTO-in-a-Box! Venruk is a unified code auditing platform designed to enforce security, code quality, architecture patterns, and compliance via static analysis and AI-driven insights.

This guide explains how to install, configure, and effectively use Venruk across your projects.

---

## What is implemented?
We've completed the following features across 4 development phases:

1. **Core Scanners Engine**: Parallelized plugin-based architecture for maximum speed.
2. **Secrets Scanner**: Detects high-entropy strings and hardcoded keys (AWS, GCP, Azure, GitHub), with **Git History Scanning** and **Live Credential Verification**.
3. **Quality Scanner**: Calculates Cyclomatic & Cognitive Complexity, Duplication, Dead Code, Length Thresholds, and Maintainability Index.
4. **Dependency Scanner**: Analyzes `requirements.txt` and `pyproject.toml` against the OSV API for CVEs.
5. **SAST Scanner**: Uses AST parsing for SQL/Command/Path injection, hardcoded auth, and weak cryptography.
6. **IaC & Container Scanners**: Parses Dockerfiles, Kubernetes YAML, and Terraform HCL for cloud misconfigurations.
7. **AI Layer**: Integrates with local LLMs (via Ollama) to answer codebase queries and generate automatic fix suggestions.
8. **Enterprise Dashboard**: A modern FastAPI-powered UI to visualize security posture and technical debt over time.
9. **Caching & Allowlisting**: Granular control via `.venrukignore` and `# venruk:ignore` inline comments, plus rapid incremental scans via `.venruk/cache.json`.

---

## 🚀 Installation & Setup

1. **Install dependencies**:
   Ensure you have Python 3.12+ and `uv` installed.
   ```bash
   uv pip install -e .
   ```

2. **Initialize your project**:
   Navigate to the root of the repository you want to scan and run:
   ```bash
   venruk init
   ```
   This generates a default `.venruk.yml` configuration file in your project.

---

## 🛠️ Core Commands

Venruk provides a powerful CLI using Typer.

### `venruk scan`
The primary command to audit your codebase.
```bash
# Run a standard scan against the current directory
venruk scan

# Scan a specific path
venruk scan /path/to/project

# Enable git history scanning for deeply buried secrets
venruk scan --git-history

# Enable live verification of found AWS/GitHub keys
venruk scan --verify-secrets

# Output the results in a specific format (e.g., JSON, SARIF, Markdown, HTML)
venruk scan --format sarif --output results.sarif
```

### `venruk config`
Manage and view your Venruk configuration.
```bash
# View your current resolved configuration
venruk config view

# Generate a new default config
venruk config generate
```

### `venruk dashboard`
Launch the interactive Enterprise Dashboard to visualize your scan results.
```bash
# Start the dashboard on http://127.0.0.1:8000
venruk dashboard start
```
*Note: Make sure to run `venruk scan` at least once before starting the dashboard so the cache is populated.*

### `venruk ask`
Interact with Venruk's AI Layer (requires Ollama running locally).
```bash
# Ask the AI a question about your code or security posture
venruk ask "How do I fix a SQL injection vulnerability in Python?"

# Specify a different local model
venruk ask "Explain Cognitive Complexity" --model llama3
```

---

## ⚙️ How it Works

1. **Discovery Phase**: When you run a scan, Venruk determines the project type (e.g., Python, Javascript, Docker, Terraform) and loads the relevant scanner plugins.
2. **Cache Check**: The engine hashes files against `.venruk/cache.json`. Unchanged files instantly pull their previous findings.
3. **Execution**: The Orchestrator runs all applicable plugins in parallel (Secrets, SAST, Quality, Dependencies, IaC).
4. **Aggregation & Ignoring**: Findings are filtered against `.venrukignore` and inline `# venruk:ignore` comments.
5. **Output**: The results are formatted to the terminal using beautiful Rich UI or exported to a file (JSON/SARIF).

## 🛡️ Ignoring Findings

If Venruk flags a false positive, you have two ways to ignore it:

**1. Inline Comments**
Add `# venruk:ignore` or `# nosec` at the end of the flagged line or the line immediately preceding it.
```python
password = "super_secret_password"  # venruk:ignore
```

**2. Path-based Allowlist**
Create a `.venrukignore` file in your project root with glob patterns:
```text
tests/fixtures/**
**/*.min.js
```
