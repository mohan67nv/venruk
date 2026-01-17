import os
import tempfile
import textwrap
from pathlib import Path
from unittest.mock import MagicMock

from codecto.core.models import Finding, FindingCategory, Location, ScanResult, Severity, ConfidenceLevel
from codecto.fixes.engine import FixEngine


def test_fix_engine_ssl_disabled():
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        config_path = temp_path / "config.yml"
        
        # Write vulnerable file
        with open(config_path, "w") as f:
            f.write(textwrap.dedent("""
                server:
                  port: 8080
                  ssl_enabled: false
            """).strip())
            
        finding = Finding(
            id="test-1",
            title="SSL explicitly disabled",
            description="SSL explicitly disabled in configuration.",
            severity=Severity.CRITICAL,
            category=FindingCategory.CONFIGURATION,
            confidence=ConfidenceLevel.HIGH,
            location=Location(
                file_path="config.yml",
                start_line=3,  # Line where `ssl_enabled: false` is
                end_line=3,
                snippet="  ssl_enabled: false"
            ),
            rule_id="CONF-SEC-CRITICAL",
            scanner="configuration"
        )
        
        result = ScanResult(
            project_name="test",
            files_scanned=1,
            lines_scanned=3,
            findings=[finding]
        )
        
        engine = FixEngine(temp_path)
        
        # Test without auto-fix (should generate diff but not modify file)
        findings = engine.process(result, auto_fix=False)
        assert len(findings) == 1
        assert getattr(findings[0], "fix_diff", None) is not None
        assert "ssl_enabled: true" in findings[0].fix_diff
        assert getattr(findings[0], "fix_suggestion", None) is not None
        
        # Verify file is unmodified
        with open(config_path, "r") as f:
            content = f.read()
            assert "ssl_enabled: false" in content
            
        # Test with auto-fix (should modify file)
        engine.process(result, auto_fix=True)
        
        # Verify file is modified
        with open(config_path, "r") as f:
            content = f.read()
            assert "ssl_enabled: true" in content
            assert "ssl_enabled: false" not in content

def test_fix_engine_hardcoded_secret():
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        py_path = temp_path / "auth.py"
        
        with open(py_path, "w") as f:
            f.write(textwrap.dedent("""
                def get_db():
                    password = "my_super_secret"
                    return connect(password)
            """).strip())
            
        finding = Finding(
            id="test-2",
            title="Hardcoded Password",
            description="Found hardcoded password.",
            severity=Severity.HIGH,
            category=FindingCategory.SECURITY,
            confidence=ConfidenceLevel.HIGH,
            location=Location(
                file_path="auth.py",
                start_line=2,
                end_line=2,
                snippet='    password = "my_super_secret"'
            ),
            rule_id="SAST-HARDCODED-001",
            scanner="sast"
        )
        
        result = ScanResult(
            project_name="test",
            files_scanned=1,
            lines_scanned=3,
            findings=[finding]
        )
        
        engine = FixEngine(temp_path)
        engine.process(result, auto_fix=True)
        
        with open(py_path, "r") as f:
            content = f.read()
            assert 'password = os.getenv("SECRET_KEY")' in content
