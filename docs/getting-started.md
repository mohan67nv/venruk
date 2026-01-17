# Getting Started with CodeCTO

Welcome to **CodeCTO**—your CTO-in-a-Box! CodeCTO is a unified code auditing platform designed to enforce security, code quality, architecture patterns, and compliance via static analysis and AI-driven insights.

This guide explains how to install, configure, and effectively use CodeCTO across your projects.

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
9. **Caching & Allowlisting**: Granular control via `.codectoignore` and `# codecto:ignore` inline comments, plus rapid incremental scans via `.codecto/cache.json`.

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
   codecto init
   ```
   This generates a default `.codecto.yml` configuration file in your project.

---

## 🛠️ Core Commands

CodeCTO provides a powerful CLI using Typer.

### `codecto scan`
The primary command to audit your codebase.
```bash
# Run a standard scan against the current directory
codecto scan

# Scan a specific path
codecto scan /path/to/project

# Enable git history scanning for deeply buried secrets
codecto scan --git-history

# Enable live verification of found AWS/GitHub keys
codecto scan --verify-secrets

# Output the results in a specific format (e.g., JSON, SARIF, Markdown, HTML)
codecto scan --format sarif --output results.sarif
```

### `codecto config`
Manage and view your CodeCTO configuration.
```bash
# View your current resolved configuration
codecto config view

# Generate a new default config
codecto config generate
```

### `codecto dashboard`
Launch the interactive Enterprise Dashboard to visualize your scan results.
```bash
# Start the dashboard on http://127.0.0.1:8000
codecto dashboard start
```
*Note: Make sure to run `codecto scan` at least once before starting the dashboard so the cache is populated.*

### `codecto ask`
Interact with CodeCTO's AI Layer (requires Ollama running locally).
```bash
# Ask the AI a question about your code or security posture
codecto ask "How do I fix a SQL injection vulnerability in Python?"

# Specify a different local model
codecto ask "Explain Cognitive Complexity" --model llama3
```

---

## ⚙️ How it Works

1. **Discovery Phase**: When you run a scan, CodeCTO determines the project type (e.g., Python, Javascript, Docker, Terraform) and loads the relevant scanner plugins.
2. **Cache Check**: The engine hashes files against `.codecto/cache.json`. Unchanged files instantly pull their previous findings.
3. **Execution**: The Orchestrator runs all applicable plugins in parallel (Secrets, SAST, Quality, Dependencies, IaC).
4. **Aggregation & Ignoring**: Findings are filtered against `.codectoignore` and inline `# codecto:ignore` comments.
5. **Output**: The results are formatted to the terminal using beautiful Rich UI or exported to a file (JSON/SARIF).

## 🛡️ Ignoring Findings

If CodeCTO flags a false positive, you have two ways to ignore it:

**1. Inline Comments**
Add `# codecto:ignore` or `# nosec` at the end of the flagged line or the line immediately preceding it.
```python
password = "super_secret_password"  # codecto:ignore
```

**2. Path-based Allowlist**
Create a `.codectoignore` file in your project root with glob patterns:
```text
tests/fixtures/**
**/*.min.js
```
