.PHONY: help install dev test lint format typecheck clean build docs benchmark-scanner lint-gate check check-full

PYTHON := python3
UV := uv
VENV := venruk-env

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

venv: ## Create virtual environment
	$(UV) venv $(VENV) --python 3.12
	@echo "Activate with: source $(VENV)/bin/activate"

install: ## Install in production mode
	$(UV) pip install .

dev: ## Install in development mode with all extras
	$(UV) pip install -e ".[dev]"

dev-all: ## Install with all extras (AI, dashboard, tree-sitter)
	$(UV) pip install -e ".[all]"

test: ## Run tests
	pytest tests/ -v --tb=short

test-cov: ## Run tests with coverage
	pytest tests/ -v --cov=src/venruk --cov-report=html --cov-report=term-missing

test-unit: ## Run only unit tests
	pytest tests/unit/ -v

test-integration: ## Run only integration tests
	pytest tests/integration/ -v -m integration

lint: ## Run linter
	ruff check src/ tests/

lint-fix: ## Run linter with auto-fix
	ruff check src/ tests/ --fix

format: ## Format code
	ruff format src/ tests/

format-check: ## Check code formatting
	ruff format src/ tests/ --check

format-check-gate: ## Format check on MRP-02 deliverables
	ruff format \
		src/venruk/app/workspace_service.py \
		src/venruk/workspace/api.py \
		tests/benchmark/scanner \
		tests/unit/app/test_workspace_service.py \
		tests/unit/app/conftest.py \
		tests/integration/devex \
		--check

typecheck: ## Run type checker
	mypy src/venruk

benchmark-scanner: ## OWASP scanner benchmark + recall gate (Wave A)
	pytest tests/benchmark/scanner/ -v --tb=short

lint-gate: ## Ruff essential rules on MRP-02 deliverables
	ruff check --select F,E,W,I \
		src/venruk/app/workspace_service.py \
		src/venruk/app/scan_service.py \
		src/venruk/stages/scanning.py \
		src/venruk/scanners/external/ \
		src/venruk/platform/capability_taxonomy.py \
		src/venruk/workspace/api.py \
		tests/benchmark/scanner \
		tests/unit/scanners/test_oss_runners.py \
		tests/unit/app/test_workspace_service.py \
		tests/unit/app/conftest.py \
		tests/integration/devex

check: lint-gate format-check-gate test-gate benchmark-scanner ## Wave A CI gate (IR S1)

test-gate: ## Wave A regression tests (scoped)
	pytest \
		tests/unit/app/test_workspace_service.py \
		tests/unit/workspace/test_workspace_foundation.py \
		tests/unit/scanners/test_large_fixture_seeded.py \
		tests/unit/scanners/test_oss_runners.py \
		tests/unit/platform/test_capability_taxonomy.py \
		tests/unit/integrations/test_mcp_server.py \
		tests/unit/workflow/test_workflow_publishers.py \
		tests/unit/plugins/test_loader_parity.py \
		tests/integration/test_orchestrator_workspace_parity.py \
		tests/integration/test_cli.py::test_cli_version \
		tests/integration/test_cli.py::test_cli_info \
		tests/integration/test_cli.py::test_cli_info_with_path \
		tests/integration/test_cli.py::test_config_show_command \
		tests/integration/test_cli.py::test_config_view_command \
		tests/integration/devex \
		-v --tb=short

check-full: lint format-check typecheck test ## Full repo check (Wave B target)

clean: ## Clean build artifacts
	rm -rf build/ dist/ *.egg-info .pytest_cache .mypy_cache .ruff_cache htmlcov/ .coverage
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

build: clean ## Build distribution packages
	$(PYTHON) -m build

scan: ## Run venruk on itself (dogfooding)
	venruk scan

scan-full: ## Run full venruk scan on itself
	venruk scan --profile enterprise
