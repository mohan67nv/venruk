"""
TLS/SSL security rules — B501-B507 + extended certificate and protocol checks.

Performance: all rules gate on ctx.has_ssl before any AST walk.
Semantic layer: rules check *both* positional args and keyword args
to correctly identify safe vs unsafe usage of the same function.
"""

from __future__ import annotations

import ast

from codecto.core.models import ConfidenceLevel, Finding, FindingCategory, Location, Severity
from codecto.parsers.base import AstNode

from ..rule_context import ImportContext


def _loc(node: ast.AST, file_path: str) -> Location:
    return Location(
        file_path=file_path,
        start_line=getattr(node, "lineno", 1),
        end_line=getattr(node, "end_lineno", getattr(node, "lineno", 1)),
        start_col=getattr(node, "col_offset", 0),
        end_col=getattr(node, "end_col_offset", 0),
    )


def _finding(rule_id: str, title: str, desc: str, severity: Severity,
             node: ast.AST, file_path: str, scanner: str,
             cwe: str, owasp: str, fix: str,
             confidence: ConfidenceLevel = ConfidenceLevel.HIGH) -> Finding:
    return Finding(
        id=rule_id, title=title, description=desc,
        severity=severity, category=FindingCategory.SECURITY,
        confidence=confidence, location=_loc(node, file_path),
        rule_id=rule_id, scanner=scanner,
        cwe_id=cwe, owasp_id=owasp, fix_suggestion=fix,
    )


def _kw_value(call: ast.Call, name: str) -> ast.expr | None:
    for kw in call.keywords:
        if kw.arg == name:
            return kw.value
    return None


def _is_false_or_none(node: ast.expr | None) -> bool:
    """Return True if the node is a False/None constant."""
    if node is None:
        return False
    return isinstance(node, ast.Constant) and node.value in (False, None)


def _attr_name(node: ast.expr) -> str:
    """Return 'module.ATTR' for attribute access, or just the id for names."""
    if isinstance(node, ast.Attribute):
        if isinstance(node.value, ast.Name):
            return f"{node.value.id}.{node.attr}"
        return node.attr
    if isinstance(node, ast.Name):
        return node.id
    return ""


# ---------------------------------------------------------------------------
# B501 — requests / httpx with verify=False  (CWE-295)
# ---------------------------------------------------------------------------

_HTTP_VERIFY_FUNCS = {
    "get", "post", "put", "patch", "delete", "head", "options", "request", "send",
}


def check_ssl_no_verify(root: AstNode, file_path: str, scanner: str,
                         ctx: ImportContext) -> list[Finding]:
    """Detect requests/httpx calls with verify=False (disables certificate validation)."""
    if not ctx.has_requests and not ctx.has_httpx:
        return []
    if not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
        if name not in _HTTP_VERIFY_FUNCS:
            continue
        verify = _kw_value(node, "verify")
        if _is_false_or_none(verify):
            findings.append(_finding(
                "SAST-TLS-B501",
                "TLS certificate verification disabled (B501)",
                "HTTP request made with `verify=False` disables TLS certificate validation. "
                "Man-in-the-middle attacks can intercept all traffic without detection.",
                Severity.HIGH, node, file_path, scanner,
                "CWE-295", "A02:2021",
                "Remove `verify=False`. If using a custom CA: "
                "`verify='/path/to/ca-bundle.crt'`",
            ))
    return findings


# ---------------------------------------------------------------------------
# B502 — ssl.wrap_socket with ssl_version=SSLv2/SSLv3  (CWE-326)
# ---------------------------------------------------------------------------

_BROKEN_SSL_PROTOCOLS = {
    "PROTOCOL_SSLv2", "PROTOCOL_SSLv3",
    "PROTOCOL_TLSv1", "PROTOCOL_TLSv1_1",   # deprecated
}

_DEPRECATED_TLS_PROTOCOLS = {"PROTOCOL_TLSv1", "PROTOCOL_TLSv1_1"}


def check_ssl_broken_protocol(root: AstNode, file_path: str, scanner: str,
                               ctx: ImportContext) -> list[Finding]:
    """Detect use of broken/deprecated SSL/TLS protocol versions."""
    if not ctx.has_ssl or not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        # Check keyword argument ssl_version=ssl.PROTOCOL_SSLv2
        ssl_ver = _kw_value(node, "ssl_version")
        if ssl_ver:
            proto = _attr_name(ssl_ver)
            short = proto.split(".")[-1]
            if short in _BROKEN_SSL_PROTOCOLS:
                is_deprecated = short in _DEPRECATED_TLS_PROTOCOLS
                findings.append(_finding(
                    "SAST-TLS-B502",
                    f"Broken SSL/TLS protocol: {short} (B502)",
                    f"`ssl_version={proto}` uses a "
                    f"{'deprecated' if is_deprecated else 'broken'} protocol. "
                    "SSLv2/SSLv3 are completely broken; TLS 1.0/1.1 are deprecated.",
                    Severity.HIGH if not is_deprecated else Severity.MEDIUM,
                    node, file_path, scanner,
                    "CWE-326", "A02:2021",
                    "Use `ssl.PROTOCOL_TLS_CLIENT` and set `minimum_version=ssl.TLSVersion.TLSv1_2`",
                ))
        # Check SSLContext with minimum_version set to broken version
        min_ver = _kw_value(node, "minimum_version")
        if min_ver:
            ver_name = _attr_name(min_ver)
            if "SSLv2" in ver_name or "SSLv3" in ver_name or "TLSv1" == ver_name.split(".")[-1]:
                findings.append(_finding(
                    "SAST-TLS-B502",
                    f"Insecure minimum TLS version: {ver_name}",
                    f"SSLContext configured with minimum_version={ver_name}. "
                    "This allows clients to negotiate broken protocols.",
                    Severity.HIGH, node, file_path, scanner,
                    "CWE-326", "A02:2021",
                    "Set `ctx.minimum_version = ssl.TLSVersion.TLSv1_2` or higher.",
                ))
    return findings


# ---------------------------------------------------------------------------
# B503/B504 — ssl.wrap_socket without cert_reqs  (CWE-295)
# ---------------------------------------------------------------------------

def check_ssl_no_cert_reqs(root: AstNode, file_path: str, scanner: str,
                            ctx: ImportContext) -> list[Finding]:
    """Detect ssl.wrap_socket / SSLContext without peer certificate verification."""
    if not ctx.has_ssl or not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        fname = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")

        if fname == "wrap_socket":
            cert_reqs = _kw_value(node, "cert_reqs")
            if cert_reqs:
                val = _attr_name(cert_reqs)
                if "CERT_NONE" in val or "CERT_OPTIONAL" in val:
                    findings.append(_finding(
                        "SAST-TLS-B503",
                        f"SSL wrap_socket with {val} (B503)",
                        f"`wrap_socket(cert_reqs={val})` does not require a valid "
                        "peer certificate, enabling MITM attacks.",
                        Severity.HIGH, node, file_path, scanner,
                        "CWE-295", "A02:2021",
                        "Use `cert_reqs=ssl.CERT_REQUIRED` and provide a valid CA bundle.",
                    ))

        # SSLContext.check_hostname = False or verify_mode = CERT_NONE
        if fname in {"check_hostname", "__setattr__"}:
            pass  # handled below via assignment

    # Also check assignments: ctx.check_hostname = False
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Attribute):
                attr = target.attr
                if attr == "check_hostname" and _is_false_or_none(node.value):
                    findings.append(_finding(
                        "SAST-TLS-B504",
                        "SSL check_hostname disabled (B504)",
                        "`SSLContext.check_hostname = False` disables hostname verification. "
                        "Certificates from any host will be accepted.",
                        Severity.HIGH, node, file_path, scanner,
                        "CWE-295", "A02:2021",
                        "Keep `check_hostname = True` (the default for PROTOCOL_TLS_CLIENT).",
                    ))
                elif attr == "verify_mode":
                    if isinstance(node.value, ast.Attribute):
                        if "CERT_NONE" in node.value.attr:
                            findings.append(_finding(
                                "SAST-TLS-B504",
                                "SSL verify_mode set to CERT_NONE",
                                "`SSLContext.verify_mode = ssl.CERT_NONE` disables "
                                "certificate validation entirely.",
                                Severity.HIGH, node, file_path, scanner,
                                "CWE-295", "A02:2021",
                                "Set `ctx.verify_mode = ssl.CERT_REQUIRED`.",
                            ))
    return findings


# ---------------------------------------------------------------------------
# B505 — Weak key size for asymmetric crypto  (CWE-326)
# ---------------------------------------------------------------------------

_RSA_MIN = 2048
_EC_MIN = 224
_DSA_MIN = 2048


def check_weak_key_size(root: AstNode, file_path: str, scanner: str,
                         ctx: ImportContext) -> list[Finding]:
    """Detect RSA/DSA/EC keys generated below minimum recommended sizes."""
    if not ctx.has_cryptography and not ctx.has_pycrypto:
        return []
    if not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        fname = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")

        if fname in {"generate_private_key", "generate", "new"}:
            # RSA/DSA key_size keyword
            ks = _kw_value(node, "key_size")
            if ks and isinstance(ks, ast.Constant) and isinstance(ks.value, int):
                if ks.value < _RSA_MIN:
                    findings.append(_finding(
                        "SAST-TLS-B505",
                        f"Weak asymmetric key size: {ks.value} bits (B505)",
                        f"Key generated with {ks.value} bits. RSA/DSA keys below "
                        f"{_RSA_MIN} bits are computationally feasible to break.",
                        Severity.HIGH, node, file_path, scanner,
                        "CWE-326", "A02:2021",
                        f"Use at least {_RSA_MIN} bits for RSA/DSA. "
                        "For ECC, use P-256 (256-bit) or P-384 minimum.",
                    ))
            # Positional key_size (RSA.generate(1024))
            if node.args and len(node.args) >= 1:
                arg = node.args[0]
                if isinstance(arg, ast.Constant) and isinstance(arg.value, int):
                    if 512 <= arg.value < _RSA_MIN:
                        findings.append(_finding(
                            "SAST-TLS-B505",
                            f"Weak asymmetric key size: {arg.value} bits (B505)",
                            f"Key generated with {arg.value} bits positional argument. "
                            f"RSA/DSA keys below {_RSA_MIN} bits are insecure.",
                            Severity.HIGH, node, file_path, scanner,
                            "CWE-326", "A02:2021",
                            f"Use `key_size={_RSA_MIN}` or higher.",
                        ))
    return findings


# ---------------------------------------------------------------------------
# B506 — yaml.load without SafeLoader  (already in injection.py but here
#         as a TLS/config cousin for completeness — will dedup in scanner)
# B507 — Paramiko host key policy set to AutoAddPolicy  (CWE-295)
# ---------------------------------------------------------------------------

def check_paramiko_autoadd(root: AstNode, file_path: str, scanner: str,
                            ctx: ImportContext) -> list[Finding]:
    """Detect Paramiko SSHClient.set_missing_host_key_policy(AutoAddPolicy())."""
    if not ctx.imports_any("paramiko") or not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        fname = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
        if fname != "set_missing_host_key_policy":
            continue
        if not node.args:
            continue
        policy_arg = node.args[0]
        # AutoAddPolicy() — call node whose func name contains 'AutoAddPolicy'
        if isinstance(policy_arg, ast.Call):
            policy_name = _attr_name(policy_arg.func)
            if "AutoAddPolicy" in policy_name or "WarningPolicy" in policy_name:
                findings.append(_finding(
                    "SAST-TLS-B507",
                    f"Paramiko {policy_name.split('.')[-1]} disables host key verification (B507)",
                    f"`set_missing_host_key_policy({policy_name}())` automatically trusts "
                    "unknown SSH host keys, enabling man-in-the-middle attacks.",
                    Severity.HIGH, node, file_path, scanner,
                    "CWE-295", "A02:2021",
                    "Use `RejectPolicy` in production, or `WarningPolicy` for development. "
                    "Load known host keys: `client.load_system_host_keys()`",
                ))
    return findings


# ---------------------------------------------------------------------------
# requests-specific: custom CA path (not a vulnerability but ensure it's set)
# B509 — use of httplib without TLS  (CWE-319)
# ---------------------------------------------------------------------------

def check_httplib_plaintext(root: AstNode, file_path: str, scanner: str,
                             ctx: ImportContext) -> list[Finding]:
    """Detect use of http.client.HTTPConnection (not HTTPS) with sensitive operations."""
    if not ctx.imports_any("http.client", "httplib") or not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        full = _attr_name(node.func)
        if "HTTPConnection" in full and "HTTPS" not in full:
            findings.append(_finding(
                "SAST-TLS-B509",
                "Plaintext HTTP connection (http.client.HTTPConnection)",
                "`HTTPConnection` sends data without encryption. "
                "Use `HTTPSConnection` to encrypt traffic in transit.",
                Severity.MEDIUM, node, file_path, scanner,
                "CWE-319", "A02:2021",
                "Replace with `http.client.HTTPSConnection(host)`",
                ConfidenceLevel.MEDIUM,
            ))
    return findings
