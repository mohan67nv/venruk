import re
from dataclasses import dataclass
from typing import List

@dataclass
class SecretPattern:
    id: str
    name: str
    regex: re.Pattern
    severity: str

PATTERNS: List[SecretPattern] = [
    SecretPattern(
        id="SEC-AWS-001",
        name="AWS Access Key ID",
        regex=re.compile(r"(A3T[A-Z0-9]|AKIA|AGPA|AIDA|AROA|AIPA|ANPA|ANVA|ASIA)[A-Z0-9]{16}"),
        severity="critical"
    ),
    SecretPattern(
        id="SEC-AWS-002",
        name="AWS Secret Access Key",
        regex=re.compile(r"(?i)aws_secret_access_key\s*={0,1}\s*([a-zA-Z0-9/+=]{40})"),
        severity="critical"
    ),
    SecretPattern(
        id="SEC-GCP-001",
        name="Google Cloud API Key",
        regex=re.compile(r"AIza[0-9A-Za-z\\-_]{35}"),
        severity="critical"
    ),
    SecretPattern(
        id="SEC-AZURE-001",
        name="Azure Storage Account Key",
        regex=re.compile(r"[a-zA-Z0-9/+]{86}=="),
        severity="high"
    ),
    SecretPattern(
        id="SEC-GITHUB-001",
        name="GitHub Personal Access Token",
        regex=re.compile(r"ghp_[0-9a-zA-Z]{36}"),
        severity="critical"
    ),
    SecretPattern(
        id="SEC-GITHUB-002",
        name="GitHub OAuth Token",
        regex=re.compile(r"gho_[0-9a-zA-Z]{36}"),
        severity="critical"
    ),
    SecretPattern(
        id="SEC-SLACK-001",
        name="Slack Token",
        regex=re.compile(r"xox[baprs]-[0-9a-zA-Z]{10,48}"),
        severity="critical"
    ),
    SecretPattern(
        id="SEC-STRIPE-001",
        name="Stripe Secret Key",
        regex=re.compile(r"sk_live_[0-9a-zA-Z]{24}"),
        severity="critical"
    ),
    SecretPattern(
        id="SEC-RSA-001",
        name="RSA Private Key",
        regex=re.compile(r"-----BEGIN RSA PRIVATE KEY-----"),
        severity="critical"
    ),
    SecretPattern(
        id="SEC-GENERIC-001",
        name="Generic Password in URL",
        regex=re.compile(r"[a-zA-Z]{3,10}://[^/\\s:]+:[^/\\s:]+@[^/\\s:]+"),
        severity="high"
    )
]
