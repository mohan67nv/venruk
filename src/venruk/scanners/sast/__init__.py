"""
SAST engine — Static Application Security Testing.

Architecture
------------
1. ImportContext (rule_context.py) — runs ONCE per file, O(N) over
   import nodes only. Builds a context object every rule can query
   in O(1) to decide whether to run at all.

2. Pattern rules — fast AST structural matching. Each rule gates on
   ctx.imports_any() before walking the full tree.

3. Taint tracking (Phase 1) — local single-function parameter→sink flows.
   Catches injection paths that pattern matching misses.

4. JS/TS rules — tree-sitter based, runs on .js/.jsx/.ts/.tsx files.

Performance principle
---------------------
- A Python file that imports neither ssl nor requests never pays the
  cost of TLS or SSRF rules.
- All rules return [] immediately when their pre-check fails.
- No rule rescans imports; they all use the pre-built ImportContext.

Coverage (Python): 60+ rule IDs across OWASP Top 10, Bandit B101-B703,
  TLS/SSL B501-B507, JWT, CORS, ReDoS, log injection.
Coverage (JS/TS):  8 rule IDs covering OWASP Top 10 for Node.js.
"""

from __future__ import annotations

import ast
import os

from venruk.core.models import Finding, ScanContext
from venruk.parsers.base import ParserProtocol
from venruk.parsers.python_ast import PythonAstParser
from venruk.parsers.tree_sitter_parser import TreeSitterParser
from venruk.plugins.base import BaseScannerPlugin
from venruk.utils.logger import get_logger

from .rule_context import ImportContext, build_context
from .rules.hardcoded import check_hardcoded_credentials, check_weak_cryptography
from .rules.injection import (
    check_command_injection,
    check_insecure_deserialization,
    check_open_redirect,
    check_path_traversal,
    check_sql_injection,
    check_ssrf,
    check_xxe,
)
from .rules.injection_js import (
    check_js_command_injection,
    check_js_hardcoded_credentials,
    check_js_path_traversal,
    check_js_sql_injection,
    check_js_ssrf,
    check_js_weak_cryptography,
    check_js_xss,
)
from .rules.insecure_imports import check_insecure_imports
from .rules.security_config import (
    check_assert_security,
    check_bare_except_swallow,
    check_bind_all_interfaces,
    check_chmod_permissive,
    check_django_settings,
    check_flask_debug,
    check_insecure_tempfile,
    check_lxml_xxe,
)
from .rules.tls_ssl import (
    check_httplib_plaintext,
    check_paramiko_autoadd,
    check_ssl_broken_protocol,
    check_ssl_no_cert_reqs,
    check_ssl_no_verify,
    check_weak_key_size,
)
from .rules.web_security import (
    check_cors_wildcard,
    check_django_mark_safe,
    check_jinja2_autoescape,
    check_jwt_issues,
    check_log_injection,
    check_mako_injection,
    check_redos,
)
from .rules.header_injection import check_header_injection
from .rules.header_injection_js import check_js_header_injection
from .rules.privacy import check_pii_in_logs, check_privacy
from .rules.logic_flaws import check_logic_flaws
from .rules.auth_access import check_auth_access
from .rules.auth_access_js import check_js_auth_access
from .rules.api_security import check_api_security
from .rules.ai_trust import check_ai_trust
from .taint import check_taint_flows
from venruk.scanners.rulepack.executor import RulePackExecutor

logger = get_logger(__name__)

_JS_EXTENSIONS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
_PY_EXTENSIONS = {".py", ".pyw"}


class SASTScanner(BaseScannerPlugin):
    """
    Static Application Security Testing — OWASP Top 10, Bandit-equivalent,
    TLS/SSL, JWT, CORS, template injection, taint tracking.

    Python + JavaScript/TypeScript support.
    """

    _name = "sast"
    _version = "0.3.0"
    _description = (
        "OWASP Top 10 + Bandit-equivalent SAST rules — "
        "Python (60+ rules) and JavaScript/TypeScript (8 rules)"
    )
    _categories = ["security"]
    _supported_languages = ["python", "javascript", "typescript"]

    def _get_parser(self, file_path: str) -> tuple[ParserProtocol | None, str]:
        ext = os.path.splitext(file_path)[1].lower()
        if ext in _PY_EXTENSIONS:
            return PythonAstParser(), "python"
        if ext in _JS_EXTENSIONS:
            try:
                return TreeSitterParser("javascript"), "javascript"
            except Exception as e:
                logger.debug("tree_sitter_js_unavailable", file=file_path, error=str(e))
                return None, "javascript"
        return None, "unknown"

    def scan(self, context: ScanContext) -> list[Finding]:
        findings: list[Finding] = []

        for file_path in context.manifest.source_files:
            full_path = os.path.join(context.manifest.root_path, file_path)
            ext = os.path.splitext(str(file_path))[1].lower()

            try:
                with open(full_path, encoding="utf-8") as f:
                    content = f.read()
            except OSError as e:
                logger.warning("sast_file_read_error", file=str(file_path), error=str(e))
                continue

            # ES3 beta — Java/Go line rules (MRP-03) before full tree-sitter wiring
            if ext == ".java":
                from venruk.scanners.sast.rules.injection_java import check_java_source

                findings.extend(check_java_source(content, str(file_path), self._name))
                continue
            if ext == ".go":
                from venruk.scanners.sast.rules.injection_go import check_go_source

                findings.extend(check_go_source(content, str(file_path), self._name))
                continue

            parser, lang = self._get_parser(str(file_path))
            if not parser:
                continue

            try:
                root_node = parser.parse(content, str(file_path))

                if lang == "python":
                    findings.extend(
                        _run_python_rules(root_node, str(file_path), self._name)
                    )
                elif lang == "javascript":
                    findings.extend(
                        _run_js_rules(root_node, str(file_path), self._name)
                    )

            except Exception as e:
                logger.warning("sast_file_error", file=str(file_path), error=str(e))

        findings.extend(RulePackExecutor().execute(context, scanner_name=self._name))
        logger.debug("sast_scan_complete", found=len(findings))
        return findings


# ── Python rule runner ─────────────────────────────────────────────────────

def _run_python_rules(root_node, file_path: str, scanner_name: str) -> list[Finding]:
    """
    Run all Python SAST rules.

    Performance: build ImportContext once, pass to every rule.
    Each rule gates on ctx flags before doing any AST walk.
    """
    raw = root_node.raw_node
    ctx: ImportContext = build_context(raw)

    # Use a local parser instance only needed for legacy rule signatures
    from venruk.parsers.python_ast import PythonAstParser as _P
    parser = _P()

    f: list[Finding] = []

    # ── Injection / flow rules (pattern-matching) ──────────────────────────
    f.extend(check_sql_injection(parser, root_node, file_path, scanner_name))
    f.extend(check_command_injection(parser, root_node, file_path, scanner_name))
    f.extend(check_path_traversal(parser, root_node, file_path, scanner_name))
    f.extend(check_ssrf(parser, root_node, file_path, scanner_name))
    f.extend(check_insecure_deserialization(parser, root_node, file_path, scanner_name))
    f.extend(check_xxe(parser, root_node, file_path, scanner_name))
    f.extend(check_open_redirect(parser, root_node, file_path, scanner_name))

    # ── Hardcoded secrets + weak crypto ───────────────────────────────────
    f.extend(check_hardcoded_credentials(parser, root_node, file_path, scanner_name))
    f.extend(check_weak_cryptography(parser, root_node, file_path, scanner_name))

    # ── Taint tracking Phase 1 (parameter → sink flows) ───────────────────
    f.extend(check_taint_flows(parser, root_node, file_path, scanner_name))

    # ── Import-based rules (fastest — O(imports) each) ────────────────────
    f.extend(check_insecure_imports(root_node, file_path, scanner_name, ctx))

    # ── Security configuration rules ──────────────────────────────────────
    f.extend(check_assert_security(root_node, file_path, scanner_name, ctx))
    f.extend(check_chmod_permissive(root_node, file_path, scanner_name, ctx))
    f.extend(check_bind_all_interfaces(root_node, file_path, scanner_name, ctx))
    f.extend(check_insecure_tempfile(root_node, file_path, scanner_name, ctx))
    f.extend(check_bare_except_swallow(root_node, file_path, scanner_name, ctx))
    f.extend(check_flask_debug(root_node, file_path, scanner_name, ctx))
    f.extend(check_lxml_xxe(root_node, file_path, scanner_name, ctx))
    f.extend(check_django_settings(root_node, file_path, scanner_name, ctx))

    # ── TLS / SSL rules ────────────────────────────────────────────────────
    f.extend(check_ssl_no_verify(root_node, file_path, scanner_name, ctx))
    f.extend(check_ssl_broken_protocol(root_node, file_path, scanner_name, ctx))
    f.extend(check_ssl_no_cert_reqs(root_node, file_path, scanner_name, ctx))
    f.extend(check_weak_key_size(root_node, file_path, scanner_name, ctx))
    f.extend(check_paramiko_autoadd(root_node, file_path, scanner_name, ctx))
    f.extend(check_httplib_plaintext(root_node, file_path, scanner_name, ctx))

    # ── Web / auth rules ───────────────────────────────────────────────────
    f.extend(check_jinja2_autoescape(root_node, file_path, scanner_name, ctx))
    f.extend(check_mako_injection(root_node, file_path, scanner_name, ctx))
    f.extend(check_django_mark_safe(root_node, file_path, scanner_name, ctx))
    f.extend(check_jwt_issues(root_node, file_path, scanner_name, ctx))
    f.extend(check_cors_wildcard(root_node, file_path, scanner_name, ctx))
    f.extend(check_redos(root_node, file_path, scanner_name, ctx))
    f.extend(check_log_injection(root_node, file_path, scanner_name, ctx))
    f.extend(check_header_injection(root_node, file_path, scanner_name, ctx))
    f.extend(check_privacy(root_node, file_path, scanner_name, ctx))
    f.extend(check_logic_flaws(root_node, file_path, scanner_name, ctx))
    f.extend(check_auth_access(root_node, file_path, scanner_name, ctx))
    f.extend(check_api_security(root_node, file_path, scanner_name, ctx))
    f.extend(check_ai_trust(root_node, file_path, scanner_name, ctx))

    return f


# ── JS/TS rule runner ──────────────────────────────────────────────────────

def _run_js_rules(root_node, file_path: str, scanner_name: str) -> list[Finding]:
    f: list[Finding] = []
    f.extend(check_js_sql_injection(root_node, file_path, scanner_name))
    f.extend(check_js_command_injection(root_node, file_path, scanner_name))
    f.extend(check_js_path_traversal(root_node, file_path, scanner_name))
    f.extend(check_js_ssrf(root_node, file_path, scanner_name))
    f.extend(check_js_xss(root_node, file_path, scanner_name))
    f.extend(check_js_hardcoded_credentials(root_node, file_path, scanner_name))
    f.extend(check_js_weak_cryptography(root_node, file_path, scanner_name))
    f.extend(check_js_header_injection(root_node, file_path, scanner_name))
    f.extend(check_js_auth_access(root_node, file_path, scanner_name))
    return f
