# Venruk Enterprise Guide

Venruk is built to scale from solo developers to massive enterprise engineering teams. This guide covers how to deploy and utilize Venruk within an enterprise environment, prioritizing security, compliance, and developer productivity.

## 1. Air-Gapped / Privacy-First AI Setup

Many enterprises cannot send proprietary source code to external APIs like OpenAI, DeepSeek, or Anthropic. 

Venruk supports a **Local Provider** using [Ollama](https://ollama.ai), allowing you to run powerful Large Language Models entirely on your own infrastructure.

### Configuring Local AI

To use the local provider, ensure Ollama is installed and running on your network.

1. Set the AI Provider in `venruk.yml`:
```yaml
ai:
  provider: "local"
  model: "deepseek-coder:33b"  # or 'llama3'
```
2. By default, Venruk connects to `http://localhost:11434`.

**Benefits**:
* Zero data egress.
* SOC2 and HIPAA compliant by default.
* No token usage costs.

## 2. CI/CD Pipeline Integration

Venruk is designed to run automatically on every Pull Request (PR) to act as an automated code reviewer and security gate.

### GitHub Actions Example

```yaml
name: Venruk PR Review
on: [pull_request]

jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Install uv
        uses: astral-sh/setup-uv@v3
        
      - name: Install Venruk
        run: curl -sL https://install.venruk.ai | bash
        
      - name: Run Venruk Review
        env:
          DEEPSEEK_API_KEY: ${{ secrets.DEEPSEEK_API_KEY }}
        run: |
          venruk review-pr . --ai
```

If any findings with `CRITICAL` severity are found, Venruk will exit with code `1`, failing the CI build.

## 3. The Enterprise Dashboard

For engineering managers and CTOs, the **CTO Score** provides a high-level view of project health. 

1. Start the dashboard: `venruk dashboard`
2. The UI aggregates findings across all your repositories.
3. Track Tech Debt, Cyclomatic Complexity, and Security Vulnerabilities over time.
4. Generates SOC2 / GDPR compliance readiness reports instantly using the `--compliance` engine.
