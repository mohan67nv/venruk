import os
import subprocess
from pathlib import Path
from typing import Optional
from codecto.utils.logger import get_logger

logger = get_logger(__name__)

class ValidationRunner:
    """Interface for running validation commands."""
    def run_lint(self, target_file: Path) -> bool:
        raise NotImplementedError

    def run_tests(self) -> bool:
        raise NotImplementedError

class PythonRunner(ValidationRunner):
    def __init__(self, root_dir: Path, use_ruff: bool = False, use_pytest: bool = False):
        self.root_dir = root_dir
        self.use_ruff = use_ruff
        self.use_pytest = use_pytest

    def run_lint(self, target_file: Path) -> bool:
        if not self.use_ruff:
            logger.debug("No supported python linter found.")
            return True # Pass by default if no linter
            
        try:
            # Run ruff check
            result = subprocess.run(
                ["uv", "run", "ruff", "check", str(target_file)],
                cwd=str(self.root_dir),
                capture_output=True,
                text=True
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Failed to run ruff: {e}")
            return False

    def run_tests(self) -> bool:
        if not self.use_pytest:
            # Fallback to python -m unittest if no pytest
            try:
                result = subprocess.run(
                    ["python", "-m", "unittest", "discover"],
                    cwd=str(self.root_dir),
                    capture_output=True,
                    text=True
                )
                return result.returncode == 0
            except Exception as e:
                logger.error(f"Failed to run unittest: {e}")
                return False
                
        try:
            # Assuming we are in a uv/poetry environment for codeCTO, but for a generic project:
            # Let's try standard pytest
            cmd = ["uv", "run", "pytest"] if (self.root_dir / "uv.lock").exists() else ["pytest"]
            result = subprocess.run(
                cmd,
                cwd=str(self.root_dir),
                capture_output=True,
                text=True
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Failed to run pytest: {e}")
            return False

class NodeRunner(ValidationRunner):
    def __init__(self, root_dir: Path):
        self.root_dir = root_dir

    def run_lint(self, target_file: Path) -> bool:
        # Check if eslint is installed
        try:
            result = subprocess.run(
                ["npx", "eslint", str(target_file)],
                cwd=str(self.root_dir),
                capture_output=True,
                text=True
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Failed to run eslint: {e}")
            return False

    def run_tests(self) -> bool:
        try:
            result = subprocess.run(
                ["npm", "test"],
                cwd=str(self.root_dir),
                capture_output=True,
                text=True
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Failed to run npm test: {e}")
            return False

class TestFrameworkDetector:
    """Detects project type and returns appropriate ValidationRunner."""
    
    @staticmethod
    def detect(root_dir: Path) -> ValidationRunner:
        # Check Python
        if (root_dir / "pyproject.toml").exists() or (root_dir / "requirements.txt").exists():
            use_ruff = False
            use_pytest = False
            
            if (root_dir / "pyproject.toml").exists():
                content = (root_dir / "pyproject.toml").read_text()
                if "ruff" in content:
                    use_ruff = True
                if "pytest" in content:
                    use_pytest = True
                    
            return PythonRunner(root_dir, use_ruff, use_pytest)
            
        # Check Node.js
        if (root_dir / "package.json").exists():
            return NodeRunner(root_dir)
            
        # Fallback to a generic runner that just returns True (no tests configured)
        class DummyRunner(ValidationRunner):
            def run_lint(self, target_file: Path) -> bool: return True
            def run_tests(self) -> bool: return True
            
        return DummyRunner()
