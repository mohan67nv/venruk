import subprocess
from pathlib import Path
from typing import Tuple

from codecto.utils.logger import get_logger

logger = get_logger(__name__)


class TestValidator:
    """
    Validation Pipeline.
    Runs the local test suite to ensure that an AI-generated patch
    has not broken existing functionality.
    """

    def __init__(self, root_path: Path):
        self.root_path = root_path
        self.test_command = self._detect_test_runner()

    def _detect_test_runner(self) -> list[str]:
        """
        Auto-detect the best test runner for the repository.
        """
        # Python
        if (self.root_path / "pytest.ini").exists() or (self.root_path / "tests").exists():
            # Standard Python environment using uv or standard pytest
            return ["uv", "run", "pytest", "-q"]
        
        # Node.js
        if (self.root_path / "package.json").exists():
            return ["npm", "test"]
            
        # Fallback to no-op
        return []

    def validate(self) -> Tuple[bool, str]:
        """
        Execute the test runner. 
        Returns (success: bool, output: str)
        """
        if not self.test_command:
            logger.warning("test_validator_no_runner", message="No test runner detected. Skipping validation.")
            return True, "No test runner configured."

        logger.info("test_validator_start", command=" ".join(self.test_command))
        try:
            result = subprocess.run(
                self.test_command,
                cwd=self.root_path,
                capture_output=True,
                text=True,
                timeout=30,  # Prevent infinite loops in tests
            )
            
            success = result.returncode == 0
            output = result.stdout + "\n" + result.stderr
            
            if success:
                logger.info("test_validator_passed")
            else:
                logger.warning("test_validator_failed", exit_code=result.returncode)
                
            return success, output
            
        except subprocess.TimeoutExpired:
            logger.error("test_validator_timeout")
            return False, "Test suite timed out after 30 seconds."
        except Exception as e:
            logger.error("test_validator_error", error=str(e))
            return False, f"Failed to execute test runner: {str(e)}"
