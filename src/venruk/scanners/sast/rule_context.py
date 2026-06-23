"""
Rule Context — single-pass pre-computation over a Python source file.

This module runs ONCE per file before any rule executes. It builds an
ImportContext that every rule can query in O(1) instead of each rule
rescanning imports independently.

Performance principle
---------------------
A file importing neither `ssl` nor `requests` should never pay the cost
of the TLS or SSRF rules at all.  Each rule calls:

    if not ctx.imports_any("ssl", "OpenSSL"):
        return []

...and returns immediately.  The full AST walk only happens when the
pre-check passes.

Semantic layer
--------------
ImportContext also tracks:
- Aliases: `import hashlib as h` → ctx.alias("h") == "hashlib"
- From-imports: `from ssl import wrap_socket` → ctx.has_name("wrap_socket")
- Framework detection: Flask, Django, FastAPI, aiohttp
- Attribute usage counts: ctx.uses("requests.get") for hot-path gating

Usage
-----
    ctx = build_context(root_node)
    findings = check_tls(parser, root_node, file_path, scanner_name, ctx)
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field


@dataclass
class ImportContext:
    """Pre-computed import and usage information for a single Python file."""

    # Full module names imported: {"ssl", "os", "hashlib", ...}
    modules: set[str] = field(default_factory=set)

    # Aliases: {"h": "hashlib", "ET": "xml.etree.ElementTree", ...}
    aliases: dict[str, str] = field(default_factory=dict)

    # Names imported via `from X import Y`: {"wrap_socket", "SafeLoader", ...}
    from_names: set[str] = field(default_factory=set)

    # Full dotted name → local alias for from-imports
    from_aliases: dict[str, str] = field(default_factory=dict)

    # Frameworks detected
    has_flask: bool = False
    has_django: bool = False
    has_fastapi: bool = False
    has_aiohttp: bool = False
    has_requests: bool = False
    has_httpx: bool = False
    has_pyjwt: bool = False
    has_cryptography: bool = False
    has_pycrypto: bool = False
    has_yaml: bool = False
    has_pickle: bool = False
    has_subprocess: bool = False
    has_os: bool = False
    has_ssl: bool = False
    has_lxml: bool = False
    has_jinja2: bool = False
    has_mako: bool = False

    def imports_any(self, *module_prefixes: str) -> bool:
        """Return True if any of the given module prefixes are imported."""
        for prefix in module_prefixes:
            if any(m == prefix or m.startswith(prefix + ".") for m in self.modules):
                return True
            if prefix in self.aliases.values():
                return True
        return False

    def resolve(self, name: str) -> str:
        """Resolve a local name to its canonical module name (or return as-is)."""
        return self.aliases.get(name, name)

    def has_from_name(self, name: str) -> bool:
        return name in self.from_names


_FRAMEWORK_FLAGS = {
    "flask": "has_flask",
    "django": "has_django",
    "fastapi": "has_fastapi",
    "aiohttp": "has_aiohttp",
    "requests": "has_requests",
    "httpx": "has_httpx",
    "jwt": "has_pyjwt",
    "cryptography": "has_cryptography",
    "Crypto": "has_pycrypto",
    "Cryptodome": "has_pycrypto",
    "yaml": "has_yaml",
    "pickle": "has_pickle",
    "subprocess": "has_subprocess",
    "os": "has_os",
    "ssl": "has_ssl",
    "lxml": "has_lxml",
    "jinja2": "has_jinja2",
    "mako": "has_mako",
}


def build_context(root: ast.AST | None) -> ImportContext:
    """
    Single O(N) pass over the module-level import statements.
    Stops at the first non-import, non-docstring statement to stay fast
    (imports are always at the top in well-formed Python; we fall back to
    a full walk if needed).
    """
    ctx = ImportContext()
    if root is None:
        return ctx

    # Walk all nodes — imports can appear inside try/except blocks
    for node in ast.walk(root):
        if isinstance(node, ast.Import):
            for alias in node.names:
                mod = alias.name
                ctx.modules.add(mod)
                # Track top-level module (e.g. "ssl" from "ssl.SSLContext")
                top = mod.split(".")[0]
                ctx.modules.add(top)
                if alias.asname:
                    ctx.aliases[alias.asname] = mod
                _set_framework_flag(ctx, top)

        elif isinstance(node, ast.ImportFrom):
            if node.module:
                mod = node.module
                ctx.modules.add(mod)
                top = mod.split(".")[0]
                ctx.modules.add(top)
                _set_framework_flag(ctx, top)
                for alias in node.names:
                    ctx.from_names.add(alias.name)
                    if alias.asname:
                        ctx.aliases[alias.asname] = f"{mod}.{alias.name}"
                    else:
                        ctx.from_aliases[alias.name] = mod

    return ctx


def _set_framework_flag(ctx: ImportContext, module_top: str) -> None:
    flag = _FRAMEWORK_FLAGS.get(module_top)
    if flag:
        setattr(ctx, flag, True)
