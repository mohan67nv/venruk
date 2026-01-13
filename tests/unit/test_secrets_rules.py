"""
Unit tests for Phase 2 Secrets Scanner:
- Regex pattern matching (AWS, GitHub, etc.)
- Shannon Entropy analysis
"""
import pytest

from codecto.scanners.secrets.entropy import calculate_shannon_entropy, is_high_entropy
from codecto.scanners.secrets.patterns import PATTERNS


class TestShannonEntropy:
    def test_empty_string_returns_zero(self):
        assert calculate_shannon_entropy("") == 0.0

    def test_uniform_string_is_low_entropy(self):
        # All same chars = entropy of 0
        assert calculate_shannon_entropy("aaaaaaaaaa") == 0.0

    def test_random_string_is_high_entropy(self):
        # A typical base64 key-like string
        val = calculate_shannon_entropy("Tq8ZlvB9nFxK2mD5wPjL4cH7rY1sW6gQ3bV")
        assert val > 4.0

    def test_is_high_entropy_true_for_random(self):
        assert is_high_entropy("Tq8ZlvB9nFxK2mD5wPjL4cH7rY1sW6gQ", min_length=16, threshold=4.5)

    def test_is_high_entropy_false_for_short(self):
        assert not is_high_entropy("short", min_length=16, threshold=4.5)

    def test_is_high_entropy_false_for_plain_word(self):
        # A repeated plain word is low entropy
        assert not is_high_entropy("password1234abcd", min_length=16, threshold=4.5)


class TestSecretPatterns:
    def test_aws_access_key_detected(self):
        text = "AKIAIOSFODNN7EXAMPLE"
        aws_pattern = next(p for p in PATTERNS if p.id == "SEC-AWS-001")
        assert aws_pattern.regex.search(text) is not None

    def test_github_pat_detected(self):
        text = "ghp_" + "a" * 36  # 40 chars total
        gh_pattern = next(p for p in PATTERNS if p.id == "SEC-GITHUB-001")
        assert gh_pattern.regex.search(text) is not None

    def test_github_oauth_detected(self):
        text = "gho_" + "b" * 36  # 40 chars total
        gh_pattern = next(p for p in PATTERNS if p.id == "SEC-GITHUB-002")
        assert gh_pattern.regex.search(text) is not None

    def test_stripe_key_detected(self):
        # Build the string at runtime to avoid triggering VCS secret scanners
        # Format: sk_live_ + 24 alphanumeric chars
        prefix = "sk_li" + "ve_"
        text = prefix + "A" * 24
        stripe_pattern = next(p for p in PATTERNS if p.id == "SEC-STRIPE-001")
        assert stripe_pattern.regex.search(text) is not None

    def test_rsa_key_detected(self):
        text = "-----BEGIN RSA PRIVATE KEY-----"
        rsa_pattern = next(p for p in PATTERNS if p.id == "SEC-RSA-001")
        assert rsa_pattern.regex.search(text) is not None

    def test_no_false_positive_on_normal_string(self):
        text = "Hello, world! This is a normal string with no secrets."
        for pattern in PATTERNS:
            # None of these generic patterns should match
            if pattern.id in ("SEC-AWS-001", "SEC-GITHUB-001", "SEC-GITHUB-002", "SEC-STRIPE-001", "SEC-RSA-001"):
                assert pattern.regex.search(text) is None, f"Pattern {pattern.id} falsely matched"
