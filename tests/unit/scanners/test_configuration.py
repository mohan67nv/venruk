import os
import tempfile
import textwrap
from pathlib import Path
from unittest.mock import MagicMock

from codecto.core.models import FindingCategory, ScanContext, Severity
from codecto.scanners.configuration.scanner import ConfigurationScanner


def _create_mock_context(files_dict):
    """Creates a temporary directory with files and returns a mocked ScanContext."""
    temp_dir = tempfile.mkdtemp()
    
    source_files = []
    for rel_path, content in files_dict.items():
        full_path = os.path.join(temp_dir, rel_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
        source_files.append(rel_path)
        
    context = MagicMock(spec=ScanContext)
    context.manifest.root_path = temp_dir
    context.manifest.source_files = source_files
    return context, temp_dir


def test_configuration_scanner_env():
    scanner = ConfigurationScanner()
    
    env_content = textwrap.dedent("""
        # This is a comment
        API_KEY=12345ABCDE
        AWS_SECRET_ACCESS_KEY=AKIAIOSFODNN7EXAMPLE
        YOUR_API_KEY=REPLACE_ME
        DB_PASSWORD=supersecret
        NORMAL_VAR=hello
    """)
    
    context, temp_dir = _create_mock_context({".env": env_content})
    
    try:
        findings = scanner.scan(context)
        
        assert len(findings) == 3
        
        for f in findings:
            assert f.severity == Severity.HIGH
            assert f.category == FindingCategory.CONFIGURATION
            assert f.rule_id == "CONF-ENV-001"
            
        snippets = [f.location.snippet for f in findings]
        assert "API_KEY=12345ABCDE" in snippets
        assert "AWS_SECRET_ACCESS_KEY=AKIAIOSFODNN7EXAMPLE" in snippets
        assert "DB_PASSWORD=supersecret" in snippets
    finally:
        import shutil
        shutil.rmtree(temp_dir)


def test_configuration_scanner_insecure_defaults():
    scanner = ConfigurationScanner()
    
    yaml_content = textwrap.dedent("""
        server:
          debug: true
          ssl_enabled: false
          cors_allowed_origins: "*"
    """)
    
    context, temp_dir = _create_mock_context({"config.yml": yaml_content})
    
    try:
        findings = scanner.scan(context)
        
        assert len(findings) == 3
        
        rule_ids = [f.rule_id for f in findings]
        assert "CONF-SEC-HIGH" in rule_ids
        assert "CONF-SEC-CRITICAL" in rule_ids
        
        critical = [f for f in findings if f.severity == Severity.CRITICAL]
        assert len(critical) == 1
        assert "ssl_enabled: false" in critical[0].location.snippet
    finally:
        import shutil
        shutil.rmtree(temp_dir)
