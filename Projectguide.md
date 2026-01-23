# CodeCTO Project Guide

Welcome to the **CodeCTO** Project Guide! This document lists all the implemented features and commands available in the platform, providing short descriptions and proper usage examples for developers.

---

## 🚀 Installation & Quick Start

CodeCTO is built for speed and ease of use. You can install it globally via our installation script.

### 1. Fast Installation (Recommended)
This method installs CodeCTO and sets up a global alias using `uv` (the fast python package installer).
```bash
# Download and run the install script
curl -sL https://install.codecto.ai | bash
# Or run the local script if cloned
./install.sh

# Reload your shell profile
source ~/.bashrc
```

### 2. Manual Installation
```bash
git clone https://github.com/mohan67nv/codeCTO.git
cd codeCTO
uv venv
source .venv/bin/activate
uv pip install -e .
```

---

## 🛠️ Available Commands

CodeCTO is operated via a unified Typer CLI interface. Below is the list of fully implemented commands.

### 1. `codecto init`
**Description**: Initializes CodeCTO in your project directory by generating a default configuration file (`.codecto.yml`).
**Usage**:
```bash
cd my-project
codecto init
```

### 2. `codecto config view`
**Description**: Dumps the currently resolved configuration. It merges your local `.codecto.yml` with the default settings so you can see exactly how the engine is configured.
**Usage**:
```bash
codecto config view
```

### 3. `codecto config generate`
**Description**: Generates a fresh `.codecto.yml` configuration file in the current directory.
**Usage**:
```bash
codecto config generate
```

### 4. `codecto scan`
**Description**: The primary entrypoint for scanning your project. It automatically detects the language/framework, discovers files, and runs all configured scanners (SAST, secrets, architecture, quality, dependencies).
**Usage**:
```bash
# Scan the current directory
codecto scan

# Run ONLY specific engines
codecto scan --secrets
codecto scan --sast
codecto scan --quality
codecto scan --dependencies (or --deps)
codecto scan --docker
codecto scan --k8s
codecto scan --terraform (or --tf)
codecto scan --architecture (or --arch)

# Use Pre-configured Enterprise Profiles
codecto scan --profile developer    # Fast: Secrets, SAST, Quality, Dependencies
codecto scan --profile devops       # Infrastructure: Docker, K8s, Terraform
codecto scan --profile security     # Deep scan: Vulnerabilities, SAST, Supply Chain
codecto scan --profile compliance   # Audits: GDPR, SOC2, ISO27001
codecto scan --profile enterprise   # Runs everything (Nightly / CI)

# Advanced scanning options
codecto scan --explain               # Ask AI to explain high/critical findings
codecto scan --block-critical        # Exit with a non-zero code if critical findings exist (CI/CD)
codecto scan --git-history           # Scan deep into git history for buried secrets
codecto scan --verify-secrets        # Ping APIs to check if secrets are active
codecto scan --auto-fix              # Apply deterministic safe patches
codecto scan --changed -c            # Fast-path: Only scan files modified in git

# Formatting Output
codecto scan --format json --output results.json
codecto scan --format sarif --output report.sarif
```

### 5. `codecto ask` (AI Layer)
**Description**: Queries the CodeCTO AI Layer. It communicates with local LLMs (via Ollama) to answer codebase queries, explain security findings, or suggest automated patches.
**Usage**:
```bash
# Ask a question using the auto-detected provider
codecto ask "How do I mitigate a SQL injection in this project?"

# Generate a Compliance Audit (Maps findings to SOC2/GDPR)
codecto ask "Are we SOC2 compliant?" --compliance

# Force a specific Provider (deepseek, glm, or local)
codecto ask "Explain this code" --provider deepseek

# Specify a custom Ollama model for local air-gapped instances
codecto ask "Explain Cognitive Complexity" --provider local --model llama3
```

### 6. `codecto report`
**Description**: Generates standalone static reports (HTML, SARIF, JSON, Markdown) instantly from the latest cached scan results without needing to re-scan the codebase.
**Usage**:
```bash
# Generate an HTML report
codecto report --format html --output report.html

# Generate a SARIF report for GitHub Advanced Security
codecto report --format sarif --output gl_report.sarif
```

### 7. `codecto review-pr`
**Description**: A strict scan tailored for Pull Requests. Automatically exits with code `1` (failing the CI build) if any `CRITICAL` or `HIGH` findings are detected.
**Usage**:
```bash
# Block PR if any CRITICAL or HIGH issues are found (default CI gate)
codecto review-pr .

# Block PR ONLY on CRITICAL issues (ignore HIGH issues)
codecto review-pr . --no-fail-on-high

# Enable AI-powered PR review (Generates human-readable feedback on the PR)
codecto review-pr . --ai
```

### 8. `codecto release-check`
**Description**: A very strict gate designed for production deployments. It completely blocks the deployment (exit code `1`) unless the codebase achieves an `A+` or `A` grade AND has exactly `0` security vulnerabilities.
**Usage**:
```bash
codecto release-check
```

### 9. `codecto dashboard start`
**Description**: Launches the FastAPI Enterprise Dashboard. It serves a stunning web UI on localhost to visualize technical debt, severity distribution, and project maintainability.
**Usage**:
```bash
# Start the dashboard on the default port (8000)
codecto dashboard start

# Or just run the alias:
codecto dashboard
```

### 10. `codecto fix`
**Description**: A dedicated command that scans your codebase, locally applies all deterministic safe fixes (e.g. patching hardcoded secrets, repairing insecure configurations), and optionally automatically creates a GitHub Pull Request with the fixes.
**Usage**:
```bash
# Apply fixes locally
codecto fix

# Apply fixes locally and create a GitHub Pull Request (requires GITHUB_TOKEN)
codecto fix --create-pr --repo owner/repo
```

### 11. `codecto graph`
**Description**: Generates a Knowledge Graph of the codebase, tracking relationships between files, functions, dependencies, and vulnerabilities. Computes reachability/attack paths to filter out unreachable vulnerabilities.
**Usage**:
```bash
# Generate the graph and export to JSON (default)
codecto graph .

# Generate a Mermaid.js diagram for visual rendering
codecto graph . --format mermaid --output graph.mmd
```

### 12. `codecto sbom`
**Description**: Scans the project's dependencies and generates a Software Bill of Materials (SBOM) in the industry-standard CycloneDX format. Essential for Supply Chain Security compliance.
**Usage**:
```bash
# Generate SBOM
codecto sbom . --output sbom.json
```

### 13. `codecto ingest`
**Description**: Ingests JSON output from external industry-standard scanners (like Trivy or Semgrep) and normalizes it into CodeCTO's unified intelligence graph.
**Usage**:
```bash
# Ingest Trivy container scan results
codecto ingest trivy-results.json --format trivy

# Ingest Semgrep SAST results
codecto ingest semgrep-results.json --format semgrep
```

### 14. `codecto blast-radius` (Attack Simulation Engine)
**Description**: Simulates the impact of a compromised component (file, service, or vulnerability ID) by traversing the CodeCTO Knowledge Graph. Displays a visual representation of all affected downstream systems.
**Usage**:
```bash
# Display visual terminal tree
codecto blast-radius finding SEC-ENTROPY-001

# Export as Mermaid diagram
codecto blast-radius file src/auth.py --format mermaid

# Export as JSON for dashboards
codecto blast-radius service auth-service --format json
```

### 15. `codecto attack-path` (Attack Path Generator)
**Description**: Shows the inverse of Blast Radius. Calculates how an external attacker can chain nodes to reach a specific vulnerability.
**Usage**:
```bash
codecto attack-path SEC-ENTROPY-001
```

### 16. `codecto copilot` (Engineering Copilot)
**Description**: An interactive AI REPL loop that acts as your DevSecOps assistant. It feeds off your local Knowledge Graph, recent scan findings, session memory, and git history to answer deep architectural questions. Features slash commands like `/help`, `/risk`, and `/ownership`.
**Usage**:
```bash
# Launch Copilot session
codecto copilot

# Use a specific provider
codecto copilot --provider deepseek
```

---

## 🛠️ Implemented Scanner Capabilities

CodeCTO automatically discovers your project language and applies the following engines:

- **Secrets Engine**: Detects high-entropy strings and hardcoded keys (AWS, GCP, Azure, GitHub).
- **Quality Engine**: Analyzes Cyclomatic Complexity, Cognitive Complexity, Duplication, and calculates the Maintainability Index.
- **Dependency Engine**: Parses `requirements.txt` / `pyproject.toml` and cross-references them against the OSV API for CVEs.
- **SAST Engine**: Traverses ASTs to find SQL injection, Path traversal, and hardcoded authentication flaws.
- **IaC & Container Engine**: 
  - **Docker**: Detects root execution, unpinned `latest` tags, and exposed dangerous ports.
  - **Kubernetes**: Prevents `privileged: true`, ensures resource limits, and blocks privilege escalation.
  - **Terraform**: Flags open security groups (`0.0.0.0/0`) and unencrypted S3 buckets.

## 🛡️ Allowlisting & Ignoring Findings

If CodeCTO flags a false positive, you can suppress it:

**1. Inline Comments**
Add `# codecto:ignore` or `# nosec` at the end of the flagged line or the line immediately preceding it.
```python
password = "super_secret_password"  # codecto:ignore
```

**2. `.codectoignore` File**
Create a `.codectoignore` file in your project root using standard glob patterns to completely ignore specific files or directories:
```text
tests/fixtures/**
**/*.min.js
```

## 🔄 Continuous & Dashboard Features

### Real-Time Watch Mode
Watch your project directory for file changes and trigger fast, incremental scans instantly:
```bash
codecto watch
```

### Enterprise Dashboard
Launch the standalone Enterprise Dashboard to visualize your CTO score, view findings by severity, and monitor metrics:
```bash
codecto dashboard start --port 8000
```
This boots a FastAPI server backed by a SQLite database mapped locally.

