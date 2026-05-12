# Contributing to Venruk

Thank you for your interest in contributing to Venruk! 🎉

## Development Setup

```bash
# Clone the repository
git clone https://github.com/venruk/venruk.git
cd venruk

# Create virtual environment with uv
uv venv venruk-env --python 3.12
source venruk-env/bin/activate

# Install development dependencies
uv pip install -e ".[dev]"

# Verify installation
venruk --help
```

## Making Changes

1. **Fork** the repository
2. **Create** a feature branch: `git checkout -b feature/my-feature`
3. **Make** your changes
4. **Test**: `pytest tests/ -v`
5. **Lint**: `ruff check src/ tests/` (full repo) or `make lint-gate` (PR scope)
6. **Format**: `ruff format src/ tests/` or `make format-check-gate`
7. **PR gate**: `make check` — see [docs/engineering/ONBOARDING.md](docs/engineering/ONBOARDING.md)
7. **Type check**: `mypy src/venruk`
8. **Commit**: `git commit -m "feat: add my feature"`
9. **Push**: `git push origin feature/my-feature`
10. **Open** a Pull Request

## Writing Plugins

See [docs/plugins/writing-plugins.md](docs/plugins/writing-plugins.md) for the plugin development guide.

## Commit Convention

We use [Conventional Commits](https://www.conventionalcommits.org/):

- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation
- `test:` Tests
- `refactor:` Refactoring
- `chore:` Maintenance

## Code Style

- **Formatter**: Ruff (replaces Black)
- **Linter**: Ruff (replaces Flake8 + isort)
- **Type checker**: mypy (strict mode)
- **Line length**: 100 characters
- **Python**: 3.12+

## License

By contributing, you agree that your contributions will be licensed under the Apache License 2.0.
