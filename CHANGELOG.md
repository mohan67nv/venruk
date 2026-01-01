# CodeCTO — Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Project scaffolding and directory structure
- Core data models (`Finding`, `ScoreCard`, `ScanResult`)
- Plugin system with Protocol-based interface and entry point discovery
- Discovery engine (language, framework, package manager detection)
- CLI shell with Typer + Rich (scan, init, config, report commands)
- Orchestrator with profile system and parallel execution
- Scoring engine with weighted formulas and letter grades
- Configuration system (`.codecto.yml` with defaults)
- Logging with structlog
- Git integration for incremental scanning
