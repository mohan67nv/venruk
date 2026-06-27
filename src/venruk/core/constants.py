"""Application-wide constants for Venruk."""

from __future__ import annotations

# ─── Application ──────────────────────────────────────────────────────────────

APP_NAME = "venruk"
APP_VERSION = "0.1.0"
APP_DESCRIPTION = "CTO-in-a-Box — Unified code auditing platform"

# ─── Configuration ────────────────────────────────────────────────────────────

CONFIG_FILE_NAME = ".venruk.yml"
CACHE_DIR_NAME = ".venruk-cache"
RESULTS_DIR_NAME = ".venruk-results"

# ─── Default Exclude Patterns ─────────────────────────────────────────────────

DEFAULT_EXCLUDES: list[str] = [
    # Dependency directories
    "node_modules/",
    ".venv/",
    "venv/",
    "env/",
    "__pycache__/",
    ".tox/",
    ".nox/",
    # Build artifacts
    "dist/",
    "build/",
    "*.egg-info/",
    "target/",
    # IDE
    ".idea/",
    ".vscode/",
    # VCS
    ".git/",
    ".svn/",
    # OS
    ".DS_Store",
    "Thumbs.db",
    # Minified / vendored
    "*.min.js",
    "*.min.css",
    "vendor/",
    # Test fixtures (avoid scanning test vulnerable code as real findings)
    # Users can override this in config
]

# ─── Language Extensions ──────────────────────────────────────────────────────

LANGUAGE_EXTENSIONS: dict[str, list[str]] = {
    "python": [".py", ".pyw", ".pyi"],
    "javascript": [".js", ".mjs", ".cjs", ".jsx"],
    "typescript": [".ts", ".tsx", ".mts", ".cts"],
    "java": [".java"],
    "go": [".go"],
    "rust": [".rs"],
    "csharp": [".cs"],
    "kotlin": [".kt", ".kts"],
    "php": [".php"],
    "ruby": [".rb"],
    "cpp": [".cpp", ".cc", ".cxx", ".hpp", ".h"],
    "c": [".c", ".h"],
    "swift": [".swift"],
    "scala": [".scala"],
    "dart": [".dart"],
    "elixir": [".ex", ".exs"],
    "shell": [".sh", ".bash", ".zsh"],
    "html": [".html", ".htm"],
    "css": [".css", ".scss", ".sass", ".less"],
    "sql": [".sql"],
}

# Reverse lookup: extension → language
EXTENSION_TO_LANGUAGE: dict[str, str] = {}
for lang, exts in LANGUAGE_EXTENSIONS.items():
    for ext in exts:
        EXTENSION_TO_LANGUAGE[ext] = lang

# ─── Framework Detection Markers ──────────────────────────────────────────────

FRAMEWORK_MARKERS: dict[str, dict[str, str]] = {
    # Python frameworks
    "django": {"file": "manage.py", "import": "django"},
    "flask": {"import": "flask"},
    "fastapi": {"import": "fastapi"},
    "tornado": {"import": "tornado"},
    "pyramid": {"import": "pyramid"},
    # JavaScript frameworks
    "react": {"package": "react"},
    "angular": {"package": "@angular/core"},
    "vue": {"package": "vue"},
    "nextjs": {"package": "next"},
    "express": {"package": "express"},
    "nestjs": {"package": "@nestjs/core"},
    "svelte": {"package": "svelte"},
    # Java frameworks
    "spring": {"import": "org.springframework"},
    # Go frameworks
    "gin": {"import": "github.com/gin-gonic/gin"},
    "echo": {"import": "github.com/labstack/echo"},
    # Infrastructure
    "terraform": {"extension": ".tf"},
    "kubernetes": {"extension": ".yaml", "marker": "apiVersion"},
    "docker": {"file": "Dockerfile"},
}

# ─── Package Manager Markers ─────────────────────────────────────────────────

PACKAGE_MANAGER_FILES: dict[str, str] = {
    "requirements.txt": "pip",
    "setup.py": "pip",
    "setup.cfg": "pip",
    "pyproject.toml": "pip/poetry/pdm",
    "Pipfile": "pipenv",
    "Pipfile.lock": "pipenv",
    "poetry.lock": "poetry",
    "pdm.lock": "pdm",
    "package.json": "npm/yarn",
    "package-lock.json": "npm",
    "yarn.lock": "yarn",
    "pnpm-lock.yaml": "pnpm",
    "go.mod": "go",
    "go.sum": "go",
    "Cargo.toml": "cargo",
    "Cargo.lock": "cargo",
    "Gemfile": "bundler",
    "Gemfile.lock": "bundler",
    "composer.json": "composer",
    "pom.xml": "maven",
    "build.gradle": "gradle",
    "build.gradle.kts": "gradle",
}

# ─── Config File Extensions ───────────────────────────────────────────────────

CONFIG_EXTENSIONS: list[str] = [
    ".yml", ".yaml", ".json", ".toml", ".ini", ".cfg", ".conf", ".xml", ".env",
]

# ─── IaC File Patterns ────────────────────────────────────────────────────────

IAC_EXTENSIONS: list[str] = [".tf", ".tfvars"]
IAC_FILE_NAMES: list[str] = [
    "main.tf", "variables.tf", "outputs.tf", "providers.tf",
    "template.yaml", "template.json",  # CloudFormation
    "azuredeploy.json",  # ARM
    "main.bicep",  # Bicep
]

# ─── Docker File Names ────────────────────────────────────────────────────────

DOCKER_FILE_NAMES: list[str] = [
    "Dockerfile", "docker-compose.yml", "docker-compose.yaml",
    "compose.yml", "compose.yaml", ".dockerignore",
]

# ─── Kubernetes Markers ───────────────────────────────────────────────────────

K8S_API_VERSIONS: list[str] = [
    "apps/v1", "v1", "batch/v1", "networking.k8s.io/v1",
    "rbac.authorization.k8s.io/v1", "policy/v1",
]

# ─── Scan Profiles ────────────────────────────────────────────────────────────

SCAN_PROFILES: dict[str, list[str]] = {
    "developer": ["secrets", "sast", "quality", "dependencies"],
    "security": ["secrets", "sast", "dependencies", "config_audit"],
    "devops": ["docker", "kubernetes", "terraform", "config_audit"],
    "compliance": ["secrets", "sast", "dependencies", "config_audit"],
    "enterprise": [
        "secrets", "sast", "quality", "dependencies", "architecture",
        "config_audit", "docker", "kubernetes", "terraform",
    ],
}

# ─── Quick Scan Modules (Default) ────────────────────────────────────────────

QUICK_SCAN_MODULES: list[str] = ["secrets", "quality", "sast", "dependencies"]

# CLI / profile aliases → canonical plugin entry-point names (pyproject.toml)
SCANNER_MODULE_ALIASES: dict[str, str] = {
    "k8s": "kubernetes",
    "iac": "terraform",
    "tf": "terraform",
    "deps": "dependencies",
    "arch": "architecture",
    "config": "config_audit",
}


def normalize_scanner_modules(modules: list[str] | None) -> list[str] | None:
    """Map CLI aliases to registered plugin names."""
    if modules is None:
        return None
    return [SCANNER_MODULE_ALIASES.get(m, m) for m in modules]

# ─── Scoring ──────────────────────────────────────────────────────────────────

# CTO Score dimension weights (must sum to 1.0)
SCORE_WEIGHTS: dict[str, float] = {
    "security": 0.30,
    "quality": 0.25,
    "maintainability": 0.20,
    "architecture": 0.15,
    "compliance": 0.10,
}

# Maximum useful path depth for reports
MAX_PATH_DISPLAY_LENGTH = 60
