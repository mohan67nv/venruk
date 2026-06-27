# Semgrep Parity Analysis (MRP-03 / P2-S2)

**Finding:** P2-G2-02 — Semgrep auto=0 vs Venruk=2 on medium-python-app

## Observation

| Tool | medium-python-app | Config |
|---|---:|---|
| Venruk native | 2 | default SAST + secrets |
| Semgrep `--config auto` | 0 | OWASP auto rules only |

## Root cause

Semgrep `auto` config excludes many synthetic fixture patterns Venruk's custom rules detect (hardcoded credentials in `main.py`, etc.). Not a Venruk false positive issue — **config asymmetry**.

## Fair comparison (MRP-04)

1. Run Semgrep with explicit packs: `semgrep --config p/owasp-top-ten`
2. Run Venruk composed: `venruk scan . --with semgrep` (ES4)
3. Document in competitive matrix v3

## Status

Analysis complete; composed runs scheduled MRP-04.
