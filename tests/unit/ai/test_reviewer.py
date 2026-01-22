from unittest.mock import MagicMock
from codecto.ai.reviewer import AIReviewer
from codecto.core.models import Finding, Severity, FindingCategory, ConfidenceLevel, Location


class TestAIReviewer:
    def setup_method(self):
        self.mock_provider = MagicMock()
        self.mock_provider.generate.return_value = "Mocked AI Response"
        self.reviewer = AIReviewer(self.mock_provider)
        
        self.sample_finding = Finding(
            id="TEST-001",
            title="Test Finding",
            description="This is a test vulnerability.",
            severity=Severity.HIGH,
            category=FindingCategory.SECURITY,
            confidence=ConfidenceLevel.HIGH,
            location=Location(
                file_path="src/main.py",
                start_line=10,
                end_line=10,
                snippet="password = 'secret'"
            ),
            rule_id="TEST-RULE",
            scanner="test_scanner"
        )

    def test_explain_finding(self):
        response = self.reviewer.explain_finding(self.sample_finding)
        
        assert response == "Mocked AI Response"
        self.mock_provider.generate.assert_called_once()
        kwargs = self.mock_provider.generate.call_args.kwargs
        assert "Test Finding" in kwargs["prompt"]
        assert "password = 'secret'" in kwargs["prompt"]
        assert "src/main.py" in kwargs["prompt"]
        assert self.reviewer.system_prompt in kwargs["system_prompt"]

    def test_review_pr_with_findings(self):
        response = self.reviewer.review_pr([self.sample_finding])
        
        assert response == "Mocked AI Response"
        self.mock_provider.generate.assert_called_once()
        kwargs = self.mock_provider.generate.call_args.kwargs
        assert "Code Review summary" in kwargs["prompt"]
        assert "Test Finding" in kwargs["prompt"]

    def test_review_pr_no_findings(self):
        response = self.reviewer.review_pr([])
        assert "No vulnerabilities found" in response
        self.mock_provider.generate.assert_not_called()

    def test_analyze_compliance(self):
        response = self.reviewer.analyze_compliance([self.sample_finding])
        
        assert response == "Mocked AI Response"
        self.mock_provider.generate.assert_called_once()
        kwargs = self.mock_provider.generate.call_args.kwargs
        assert "SOC2 and GDPR" in kwargs["prompt"]
        assert "Test Finding" in kwargs["prompt"]
