# CodeCTO 🛡️

CodeCTO is a unified, agentic code auditing platform designed to enforce security, code quality, architecture patterns, and compliance via static analysis and AI-driven insights. It acts as your "CTO-in-a-Box".

![CodeCTO Dashboard Placeholder](https://via.placeholder.com/800x400.png?text=CodeCTO+Enterprise+Dashboard)

## Quick Start

```bash
# Clone the repository
git clone https://github.com/your-org/codeCTO.git
cd codeCTO

# Install with dependencies via uv
uv pip install -e .

# Initialize the config in your project
codecto init

# Run a full scan
codecto scan
```

## Documentation

We have comprehensive documentation available in the `docs/` folder:

- [Getting Started & User Guide](docs/getting-started.md) - **Start Here!** Learn all the commands, how it works, and how to use it efficiently.
- [Architecture Diagram](docs/architecture.md)
- [Plugin API & Writing Plugins](docs/plugins/writing-plugins.md)

## Features at a Glance
- **Blazing Fast**: Parallelized execution via standard Python multiprocessing.
- **Deep Scanning**: Secrets (with live verification and git-history scanning), SAST (injection detection), Quality (Maintainability Index), and Dependencies (OSV CVE lookup).
- **IaC & Container Security**: Scans Dockerfiles, Kubernetes manifests, and Terraform files for cloud vulnerabilities.
- **AI-Powered**: Integrates directly with your local LLMs (via Ollama) with the `codecto ask` command to suggest automated fixes for security findings.
- **Visual Dashboard**: Provides a stunning Enterprise Dashboard UI (`codecto dashboard`) built on FastAPI.

## License
Apache 2.0
