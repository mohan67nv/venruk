# CodeCTO Architecture

## High-Level Design

CodeCTO follows a **plugin-based architecture** with a clear separation of concerns:

```
codecto scan → Discovery → Orchestrator → [Scanner Plugins] → Scoring → Reports
```

## Core Components

### 1. CLI Layer (`src/codecto/cli/`)

- Built with **Typer** (type-safe CLI framework)
- Rendered with **Rich** (beautiful terminal output)
- Commands: `scan`, `init`, `config`, `report`, `watch`, `ask`

### 2. Core Engine (`src/codecto/core/`)

- **Orchestrator**: Coordinates scan execution
- **Discovery**: Auto-detects languages, frameworks, package managers
- **Config**: YAML-based configuration with Pydantic validation
- **Git**: Diff-aware incremental scanning
- **Models**: Canonical data models (Finding, ScoreCard, ScanResult)

### 3. Plugin System (`src/codecto/plugins/`)

- **Protocol-based**: Uses Python's structural subtyping (PEP 544)
- **Entry point discovery**: Plugins are auto-discovered via `pyproject.toml` entry points
- **Registry**: Central store for all loaded plugins

### 4. Scanner Plugins (`src/codecto/scanners/`)

Each scanner is a self-contained plugin:

| Scanner | Module | Purpose |
|:---|:---|:---|
| Secrets | `secrets` | Detect leaked credentials |
| SAST | `sast` | Security vulnerabilities |
| Quality | `quality` | Code quality metrics |
| Dependencies | `dependencies` | CVEs, licenses, abandonment |
| Architecture | `architecture` | Coupling, SOLID, anti-patterns |
| Config Audit | `config_audit` | Insecure configurations |

### 5. Scoring Engine (`src/codecto/scoring/`)

Calculates weighted multi-dimensional scores:

- Security Score (30%)
- Quality Score (25%)
- Maintainability Score (20%)
- Architecture Score (15%)
- Compliance Score (10%)
- Overall CTO Score → Letter Grade (A+ to F)

### 6. Reports (`src/codecto/reports/`)

Generates output in:
- Console (Rich-formatted)
- JSON
- SARIF (GitHub/GitLab native)
- HTML
- Markdown

## Data Flow

```
Project Directory
    ↓
Discovery Engine → ProjectManifest
    ↓
Orchestrator
    ↓ (parallel)
[Secrets Scanner] [SAST Scanner] [Quality Scanner] [Dep Scanner]
    ↓
List[Finding]
    ↓
Deduplication
    ↓
Scoring Engine → ScoreCard
    ↓
ScanResult
    ↓
Report Generator → Console / JSON / SARIF / HTML
```

## Design Decisions

1. **Python `ast` for Python analysis**: Built-in, zero deps, fast
2. **Tree-sitter for multi-language** (future): Uniform AST across 40+ languages
3. **Pydantic for config validation**: Type-safe, auto-generates schemas
4. **structlog for logging**: Structured, machine-readable in CI
5. **ThreadPoolExecutor for parallelism**: Simple, sufficient for I/O-bound scanning
6. **SARIF as primary machine format**: Native GitHub/GitLab support
