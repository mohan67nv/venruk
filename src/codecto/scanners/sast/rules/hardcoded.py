"""
Hardcoded credential and weak cryptography rules.

Rule IDs follow the pattern SAST-<CATEGORY>-<NNN>.
"""

from __future__ import annotations

import ast

from codecto.core.models import ConfidenceLevel, Finding, FindingCategory, Location, Severity
from codecto.parsers.base import AstNode, ParserProtocol


def _location(node: ast.AST, file_path: str) -> Location:
    return Location(
        file_path=file_path,
        start_line=getattr(node, "lineno", 1),
        end_line=getattr(node, "end_lineno", getattr(node, "lineno", 1)),
        start_col=getattr(node, "col_offset", 0),
        end_col=getattr(node, "end_col_offset", 0),
    )


def _func_name(call: ast.Call) -> str | None:
    func = call.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return None


def _full_attr(call: ast.Call) -> str:
    func = call.func
    if isinstance(func, ast.Attribute):
        if isinstance(func.value, ast.Name):
            return f"{func.value.id}.{func.attr}"
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return ""


# ---------------------------------------------------------------------------
# Hardcoded Credentials  (CWE-798 / OWASP A07)
# ---------------------------------------------------------------------------

_SECRET_VAR_KEYWORDS = {
    "password", "passwd", "pass", "pwd",
    "secret", "secret_key", "secretkey",
    "token", "auth_token", "access_token", "refresh_token",
    "api_key", "apikey", "api_secret",
    "private_key", "privkey",
    "client_secret",
    "db_password", "database_password",
    "encryption_key",
    "signing_key",
}

# Placeholder values that are obviously not real secrets
_PLACEHOLDER_VALUES = {
    "", "xxx", "xxxx", "dummy", "test", "example", "changeme",
    "placeholder", "your_password_here", "your_token_here",
    "<your_secret>", "<secret>", "none", "null", "todo",
}


def check_hardcoded_credentials(
    parser: ParserProtocol, root: AstNode, file_path: str, scanner_name: str
) -> list[Finding]:
    """Detect hardcoded credentials: secret-named variables assigned string literals."""
    if not root.raw_node:
        return []

    findings: list[Finding] = []

    for node in ast.walk(root.raw_node):
        # Assignment: password = "hunter2"
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    _check_credential_assign(
                        target.id, node.value, node, file_path, scanner_name, findings
                    )

        # Annotated assignment: password: str = "hunter2"
        elif isinstance(node, ast.AnnAssign):
            if isinstance(node.target, ast.Name) and node.value:
                _check_credential_assign(
                    node.target.id, node.value, node, file_path, scanner_name, findings
                )

        # Keyword argument: connect(password="hunter2")
        elif isinstance(node, ast.Call):
            for kw in node.keywords:
                if kw.arg and kw.arg.lower() in _SECRET_VAR_KEYWORDS:
                    if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                        val = kw.value.value.lower()
                        if len(kw.value.value) > 3 and val not in _PLACEHOLDER_VALUES:
                            findings.append(Finding(
                                id="SAST-HARDCODED-002",
                                title=f"Hardcoded Credential — keyword argument `{kw.arg}`",
                                description=(
                                    f"Keyword argument `{kw.arg}` is a hardcoded string literal. "
                                    "Credentials embedded in source code are exposed in version control."
                                ),
                                severity=Severity.HIGH,
                                category=FindingCategory.SECURITY,
                                confidence=ConfidenceLevel.HIGH,
                                location=_location(node, file_path),
                                rule_id="SAST-HARDCODED-002",
                                scanner=scanner_name,
                                cwe_id="CWE-798",
                                owasp_id="A07:2021",
                                fix_suggestion=(
                                    f"Load `{kw.arg}` from an environment variable: "
                                    f"`os.environ.get('{kw.arg.upper()}')`"
                                ),
                            ))

    return findings


def _check_credential_assign(
    var_name: str,
    value_node: ast.expr,
    stmt_node: ast.AST,
    file_path: str,
    scanner_name: str,
    findings: list[Finding],
) -> None:
    lower = var_name.lower()
    if not any(kw in lower for kw in _SECRET_VAR_KEYWORDS):
        return
    if not isinstance(value_node, ast.Constant):
        return
    if not isinstance(value_node.value, str):
        return
    val = value_node.value
    if len(val) <= 3 or val.lower() in _PLACEHOLDER_VALUES:
        return

    findings.append(Finding(
        id="SAST-HARDCODED-001",
        title=f"Hardcoded Credential — variable `{var_name}`",
        description=(
            f"Variable `{var_name}` is assigned a hardcoded string literal. "
            "Credentials in source code are exposed in version control and build artifacts."
        ),
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=_location(stmt_node, file_path),
        rule_id="SAST-HARDCODED-001",
        scanner=scanner_name,
        cwe_id="CWE-798",
        owasp_id="A07:2021",
        fix_suggestion=(
            f"Load `{var_name}` from an environment variable: "
            f"`os.environ.get('{var_name.upper()}')`"
        ),
    ))


# ---------------------------------------------------------------------------
# Weak Cryptography  (CWE-327 / OWASP A02)
# ---------------------------------------------------------------------------

# hashlib.md5(), hashlib.sha1() — collision-vulnerable
_WEAK_HASH_NAMES = {"md5", "sha1", "sha"}

# Symmetric cipher modules known to be weak or deprecated
_WEAK_CIPHER_MODULES = {
    "Crypto.Cipher.DES",
    "Crypto.Cipher.DES3",
    "Crypto.Cipher.ARC2",
    "Crypto.Cipher.ARC4",
    "Crypto.Cipher.Blowfish",
    "Cryptodome.Cipher.DES",
    "Cryptodome.Cipher.DES3",
    "Cryptodome.Cipher.ARC2",
    "Cryptodome.Cipher.ARC4",
    "Cryptodome.Cipher.Blowfish",
}

# RSA / EC key sizes below recommended minimums
_RSA_MIN_BITS = 2048
_EC_MIN_BITS = 256


def check_weak_cryptography(
    parser: ParserProtocol, root: AstNode, file_path: str, scanner_name: str
) -> list[Finding]:
    """Detect weak hash algorithms, broken ciphers, and undersized keys."""
    if not root.raw_node:
        return []

    findings: list[Finding] = []

    # Collect imports to detect PyCryptodome / cryptography usage
    imported: set[str] = set()
    for node in ast.walk(root.raw_node):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)

    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue

        name = _func_name(node)
        full = _full_attr(node)

        # Pattern 1 — hashlib.md5() / hashlib.sha1()
        if full in {f"hashlib.{h}" for h in _WEAK_HASH_NAMES} or (
            name in _WEAK_HASH_NAMES
        ):
            # Only flag hashlib calls (not unrelated .md5 methods)
            if "hashlib" in imported or full.startswith("hashlib."):
                findings.append(Finding(
                    id="SAST-CRYPTO-001",
                    title=f"Weak Hash — `{full or name}()`",
                    description=(
                        f"`{full or name}()` uses a cryptographically broken hash algorithm. "
                        "MD5 and SHA-1 are vulnerable to collision attacks and must not be used "
                        "for security-sensitive purposes (password hashing, digital signatures, MACs)."
                    ),
                    severity=Severity.MEDIUM,
                    category=FindingCategory.SECURITY,
                    confidence=ConfidenceLevel.HIGH,
                    location=_location(node, file_path),
                    rule_id="SAST-CRYPTO-001",
                    scanner=scanner_name,
                    cwe_id="CWE-327",
                    owasp_id="A02:2021",
                    fix_suggestion=(
                        "Use SHA-256 or SHA-3: `hashlib.sha256(data).hexdigest()`. "
                        "For passwords use `bcrypt`, `argon2`, or `hashlib.scrypt`."
                    ),
                ))

        # Pattern 2 — Broken symmetric ciphers (DES, RC4, Blowfish)
        for mod in _WEAK_CIPHER_MODULES:
            if full.startswith(mod) or mod in imported:
                if name == "new":   # Cipher.DES.new(key, mode)
                    findings.append(Finding(
                        id="SAST-CRYPTO-002",
                        title=f"Weak Cipher — `{mod}`",
                        description=(
                            f"`{mod}` is a deprecated or broken symmetric cipher. "
                            "DES has a 56-bit key space; RC4 and Blowfish have known weaknesses."
                        ),
                        severity=Severity.HIGH,
                        category=FindingCategory.SECURITY,
                        confidence=ConfidenceLevel.HIGH,
                        location=_location(node, file_path),
                        rule_id="SAST-CRYPTO-002",
                        scanner=scanner_name,
                        cwe_id="CWE-327",
                        owasp_id="A02:2021",
                        fix_suggestion=(
                            "Use AES-256-GCM for symmetric encryption: "
                            "`from Crypto.Cipher import AES; AES.new(key, AES.MODE_GCM)`"
                        ),
                    ))
                break

        # Pattern 3 — Small RSA key size: rsa.generate(bits=1024)
        if name in {"generate", "generate_private_key"} and node.keywords:
            for kw in node.keywords:
                if kw.arg in {"key_size", "bits"} and isinstance(kw.value, ast.Constant):
                    size = kw.value.value
                    if isinstance(size, int) and size < _RSA_MIN_BITS:
                        findings.append(Finding(
                            id="SAST-CRYPTO-003",
                            title=f"Weak RSA Key Size — {size} bits",
                            description=(
                                f"RSA key generated with {size} bits. "
                                f"Keys below {_RSA_MIN_BITS} bits are considered insecure."
                            ),
                            severity=Severity.HIGH,
                            category=FindingCategory.SECURITY,
                            confidence=ConfidenceLevel.HIGH,
                            location=_location(node, file_path),
                            rule_id="SAST-CRYPTO-003",
                            scanner=scanner_name,
                            cwe_id="CWE-326",
                            owasp_id="A02:2021",
                            fix_suggestion=(
                                f"Use a minimum of {_RSA_MIN_BITS} bits for RSA keys: "
                                f"`rsa.generate_private_key(key_size={_RSA_MIN_BITS}, ...)`"
                            ),
                        ))

        # Pattern 4 — Hardcoded IV / nonce constant (zero IV is a common mistake)
        if name in {"new", "encrypt", "decrypt"} and node.args and len(node.args) >= 2:
            iv_arg = node.args[1]
            if isinstance(iv_arg, ast.Constant) and isinstance(iv_arg.value, (bytes, str)):
                iv_val = iv_arg.value if isinstance(iv_arg.value, bytes) else iv_arg.value.encode()
                if len(iv_val) > 0 and all(b == 0 for b in iv_val):
                    findings.append(Finding(
                        id="SAST-CRYPTO-004",
                        title="Weak Cryptography — hardcoded zero IV/nonce",
                        description=(
                            "A hardcoded all-zero IV or nonce is passed to a cipher. "
                            "Reusing a fixed IV eliminates the security guarantees of the cipher mode."
                        ),
                        severity=Severity.HIGH,
                        category=FindingCategory.SECURITY,
                        confidence=ConfidenceLevel.HIGH,
                        location=_location(node, file_path),
                        rule_id="SAST-CRYPTO-004",
                        scanner=scanner_name,
                        cwe_id="CWE-329",
                        owasp_id="A02:2021",
                        fix_suggestion=(
                            "Generate a random IV for each encryption operation: "
                            "`iv = os.urandom(16)`"
                        ),
                    ))

    return findings
