#!/usr/bin/env bash
# P-07 Wave 6 — blocking security gate (Bandit HIGH+; Trivy CRITICAL/HIGH when installed).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

echo "== Bandit (HIGH severity and above) =="
uv pip install bandit -q
uv run bandit -r src/venruk -lll -f json -o /tmp/venruk-bandit.json
echo "Bandit gate OK"

if command -v trivy >/dev/null 2>&1; then
  echo "== Trivy filesystem (CRITICAL,HIGH) =="
  trivy fs --severity CRITICAL,HIGH --exit-code 1 --scanners vuln,secret,misconfig .
  echo "Trivy gate OK"
else
  echo "Trivy not installed — skipping filesystem scan (CI workflow uses trivy-action)"
fi

echo "Security gate passed"
