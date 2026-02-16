# CodeCTO SAST Rule Catalogue

All CodeCTO SAST rules use the format **`CC-<CATEGORY>-<NNN>`**.

The category tells you the vulnerability class at a glance.
The three-digit number is sequential within the category.
Bandit and CWE references are cross-references only — they are not part of our ID.

---

## Category Index

| Prefix | Category | Count |
|--------|----------|-------|
| `CC-INJ` | Injection (SQL, command, path, SSRF, XXE, deserialization) | 13 |
| `CC-TNT` | Taint tracking (inter-statement flows) | 5 |
| `CC-CRY` | Hardcoded secrets + weak cryptography | 6 |
| `CC-TLS` | TLS/SSL misconfiguration | 7 |
| `CC-CFG` | Security configuration (assert, chmod, debug, Django) | 11 |
| `CC-IMP` | Insecure imports | 17 |
| `CC-WEB` | Web security (template injection, JWT, CORS, ReDoS, log injection) | 10 |
| `CC-JS`  | JavaScript / TypeScript rules | 8 |
| **Total** | | **77** |

---

## CC-INJ — Injection

| ID | Title | Severity | CWE | Bandit | OWASP |
|----|-------|----------|-----|--------|-------|
| CC-INJ-001 | SQL injection via string concatenation | CRITICAL | CWE-89 | — | A03 |
| CC-INJ-002 | SQL injection via format string | CRITICAL | CWE-89 | — | A03 |
| CC-INJ-003 | SQL injection via f-string | CRITICAL | CWE-89 | — | A03 |
| CC-INJ-004 | Command injection — os.system | HIGH | CWE-78 | B602 | A03 |
| CC-INJ-005 | Command injection — subprocess without list | HIGH | CWE-78 | B603 | A03 |
| CC-INJ-006 | Command injection — exec() | HIGH | CWE-78 | B102 | A03 |
| CC-INJ-007 | Path traversal — open() with user input | HIGH | CWE-22 | B601 | A01 |
| CC-INJ-008 | Path traversal — os.path.join with user input | HIGH | CWE-22 | B601 | A01 |
| CC-INJ-009 | SSRF — requests with dynamic URL | HIGH | CWE-918 | — | A10 |
| CC-INJ-010 | XXE — xml.etree without defusedxml | HIGH | CWE-611 | — | A05 |
| CC-INJ-011 | Insecure deserialization — pickle.loads | CRITICAL | CWE-502 | B301 | A08 |
| CC-INJ-012 | Insecure deserialization — yaml.load without SafeLoader | HIGH | CWE-502 | B506 | A08 |
| CC-INJ-013 | Open redirect — redirect() with user input | MEDIUM | CWE-601 | — | A01 |

---

## CC-TNT — Taint Tracking

Taint rules trace user-controlled function parameters through assignments
to dangerous sink calls. They catch injection paths that pattern rules miss.

| ID | Title | Severity | CWE | Flow |
|----|-------|----------|-----|------|
| CC-TNT-001 | Tainted parameter reaches SQL sink | CRITICAL | CWE-89 | param → execute() |
| CC-TNT-002 | Tainted parameter reaches command sink | HIGH | CWE-78 | param → os.system / subprocess |
| CC-TNT-003 | Tainted parameter reaches path sink | HIGH | CWE-22 | param → open() / os.path |
| CC-TNT-004 | Tainted parameter reaches SSRF sink | HIGH | CWE-918 | param → requests.get() |
| CC-TNT-005 | Tainted parameter reaches code execution sink | CRITICAL | CWE-94 | param → eval() / exec() |

---

## CC-CRY — Cryptography & Secrets

| ID | Title | Severity | CWE | Bandit |
|----|-------|----------|-----|--------|
| CC-CRY-001 | Hardcoded credential (string assignment) | HIGH | CWE-798 | B105/B106 |
| CC-CRY-002 | Hardcoded credential (keyword argument) | HIGH | CWE-798 | B107 |
| CC-CRY-003 | Weak hash — MD5 / SHA-1 | MEDIUM | CWE-327 | B303/B324 |
| CC-CRY-004 | Broken cipher — DES / RC4 / Blowfish | HIGH | CWE-327 | B304 |
| CC-CRY-005 | Undersized RSA key (< 2048 bits) | HIGH | CWE-326 | B505 |
| CC-CRY-006 | Hardcoded zero IV / nonce | HIGH | CWE-329 | — |

---

## CC-TLS — TLS / SSL

| ID | Title | Severity | CWE | Bandit |
|----|-------|----------|-----|--------|
| CC-TLS-001 | TLS certificate verification disabled (verify=False) | HIGH | CWE-295 | B501 |
| CC-TLS-002 | Broken SSL/TLS protocol version (SSLv2/SSLv3/TLS1.0) | HIGH | CWE-326 | B502 |
| CC-TLS-003 | ssl.wrap_socket with CERT_NONE or CERT_OPTIONAL | HIGH | CWE-295 | B503 |
| CC-TLS-004 | SSLContext.check_hostname = False | HIGH | CWE-295 | B504 |
| CC-TLS-005 | Weak asymmetric key size (< 2048 bits) | HIGH | CWE-326 | B505 |
| CC-TLS-006 | Paramiko AutoAddPolicy — no host key verification | HIGH | CWE-295 | B507 |
| CC-TLS-007 | Plaintext HTTP connection (HTTPConnection, not HTTPS) | MEDIUM | CWE-319 | B509 |

---

## CC-CFG — Security Configuration

| ID | Title | Severity | CWE | Bandit |
|----|-------|----------|-----|--------|
| CC-CFG-001 | assert used for security check | MEDIUM | CWE-617 | B101 |
| CC-CFG-002 | os.chmod with permissive mode (0o777 etc.) | MEDIUM | CWE-732 | B103 |
| CC-CFG-003 | Binding to all interfaces (0.0.0.0) | MEDIUM | CWE-605 | B104 |
| CC-CFG-004 | Insecure temp file — tempfile.mktemp() | MEDIUM | CWE-377 | B108 |
| CC-CFG-005 | Bare exception swallowed with pass | LOW | CWE-390 | B110 |
| CC-CFG-006 | Bare exception swallowed with continue | LOW | CWE-390 | B112 |
| CC-CFG-007 | Flask app.run(debug=True) | HIGH | CWE-94 | B201 |
| CC-CFG-008 | lxml parser without resolve_entities=False | HIGH | CWE-611 | B320 |
| CC-CFG-009 | Django DEBUG=True in settings | HIGH | CWE-16 | — |
| CC-CFG-010 | Django ALLOWED_HOSTS contains wildcard '*' | MEDIUM | CWE-16 | — |
| CC-CFG-011 | Django SECRET_KEY hardcoded | CRITICAL | CWE-798 | — |

---

## CC-IMP — Insecure Imports

These rules fire on the import statement itself — O(1) per file after
the ImportContext pre-scan. No AST body walk required.

| ID | Title | Severity | Bandit | Replaces With |
|----|-------|----------|--------|---------------|
| CC-IMP-001 | telnetlib — plaintext Telnet protocol | HIGH | B401 | paramiko (SSH) |
| CC-IMP-002 | ftplib — plaintext FTP | MEDIUM | B402 | SFTP/FTPS |
| CC-IMP-003 | imaplib — unencrypted IMAP risk | MEDIUM | B403 | imaplib.IMAP4_SSL |
| CC-IMP-004 | poplib — unencrypted POP3 risk | MEDIUM | B404 | poplib.POP3_SSL |
| CC-IMP-005 | smtplib — plaintext SMTP risk | MEDIUM | B405 | SMTP.starttls() |
| CC-IMP-006 | xml.etree.cElementTree — XXE vulnerable | HIGH | B406 | defusedxml |
| CC-IMP-007 | xml.dom.expatbuilder — XXE vulnerable | HIGH | B407 | defusedxml |
| CC-IMP-008 | xml.sax — XXE vulnerable | HIGH | B408 | defusedxml.sax |
| CC-IMP-009 | xml.dom.pulldom — XXE vulnerable | HIGH | B409 | defusedxml.pulldom |
| CC-IMP-010 | shelve — pickle-backed, unsafe deserialization | HIGH | B410 | JSON + schema |
| CC-IMP-011 | marshal — arbitrary Python object deserialization | HIGH | B411 | JSON |
| CC-IMP-012 | md5 (direct module) — broken hash | MEDIUM | B412 | hashlib.sha256 |
| CC-IMP-013 | sha (direct module) — SHA-1 collision risk | MEDIUM | B413 | hashlib.sha3_256 |
| CC-IMP-014 | cgi — deprecated, CGI security issues | MEDIUM | — | WSGI framework |
| CC-IMP-015 | cgitb — exposes full tracebacks to users | HIGH | — | Proper logging |
| CC-IMP-016 | xmlrpc.server — unauthenticated RPC exposure | MEDIUM | — | Add auth middleware |
| CC-IMP-017 | SimpleHTTPServer — no authentication | MEDIUM | — | Production WSGI |

---

## CC-WEB — Web Security

| ID | Title | Severity | CWE |
|----|-------|----------|-----|
| CC-WEB-001 | Jinja2 Environment(autoescape=False) | HIGH | CWE-79 |
| CC-WEB-002 | SSTI — render_template_string with user variable | CRITICAL | CWE-94 |
| CC-WEB-003 | SSTI — Mako Template from user variable | CRITICAL | CWE-94 |
| CC-WEB-004 | Django mark_safe() with dynamic content | HIGH | CWE-79 |
| CC-WEB-005 | JWT algorithms=['none'] or empty | CRITICAL | CWE-347 |
| CC-WEB-006 | JWT verify_signature=False | CRITICAL | CWE-347 |
| CC-WEB-007 | CORS wildcard origin | MEDIUM | CWE-346 |
| CC-WEB-008 | CORS wildcard + credentials=True | HIGH | CWE-346 |
| CC-WEB-009 | ReDoS — catastrophic backtracking regex | MEDIUM | CWE-400 |
| CC-WEB-010 | Log injection — user input in log message | LOW | CWE-117 |

---

## CC-JS — JavaScript / TypeScript

| ID | Title | Severity | CWE |
|----|-------|----------|-----|
| CC-JS-001 | SQL injection (JS/TS) | CRITICAL | CWE-89 |
| CC-JS-002 | Command injection — child_process.exec | HIGH | CWE-78 |
| CC-JS-003 | Command injection — eval() with user input | CRITICAL | CWE-94 |
| CC-JS-004 | Path traversal (JS/TS) | HIGH | CWE-22 |
| CC-JS-005 | SSRF — fetch / axios with dynamic URL | HIGH | CWE-918 |
| CC-JS-006 | DOM XSS — innerHTML / document.write | HIGH | CWE-79 |
| CC-JS-007 | Hardcoded credential (JS/TS) | HIGH | CWE-798 |
| CC-JS-008 | Weak cryptography — MD5/SHA1 in JS | MEDIUM | CWE-327 |

---

## Bandit Coverage Summary

| Bandit Range | Description | CodeCTO Coverage |
|---|---|---|
| B101–B112 | Misc checks | CC-CFG-001 to CC-CFG-006 (6/8 relevant) |
| B201 | Flask debug | CC-CFG-007 ✓ |
| B301–B315 | Pickle / unsafe serialisation | CC-INJ-011, CC-IMP-010/011 ✓ |
| B320 | lxml XXE | CC-CFG-008 ✓ |
| B401–B413 | Insecure imports | CC-IMP-001 to CC-IMP-013 (all 13) ✓ |
| B501–B507 | TLS/SSL | CC-TLS-001 to CC-TLS-006 ✓ |
| B601–B612 | Subprocess / shell | CC-INJ-004 to CC-INJ-006 (core patterns) ✓ |
| B701–B703 | Template injection | CC-WEB-001 to CC-WEB-004 ✓ |

**Estimated Bandit equivalence: ~65 of ~80 checks covered.**

## CWE Quick-lookup

| CWE | Name | CodeCTO rules |
|---|---|---|
| CWE-22 | Path Traversal | CC-INJ-007/008, CC-TNT-003 |
| CWE-78 | OS Command Injection | CC-INJ-004/005/006, CC-TNT-002 |
| CWE-79 | XSS | CC-WEB-001/004, CC-JS-006 |
| CWE-89 | SQL Injection | CC-INJ-001/002/003, CC-TNT-001 |
| CWE-94 | Code Injection / SSTI | CC-INJ-006, CC-WEB-002/003 |
| CWE-295 | Certificate Validation | CC-TLS-001/003/004/006 |
| CWE-319 | Cleartext Transmission | CC-TLS-007, CC-IMP-001 to 005 |
| CWE-326 | Inadequate Encryption Strength | CC-TLS-002/005, CC-CRY-005 |
| CWE-327 | Broken Crypto Algorithm | CC-CRY-003/004, CC-JS-008 |
| CWE-347 | JWT Verification | CC-WEB-005/006 |
| CWE-502 | Unsafe Deserialization | CC-INJ-011/012, CC-IMP-010/011 |
| CWE-611 | XXE | CC-INJ-010, CC-CFG-008, CC-IMP-006 to 009 |
| CWE-798 | Hardcoded Credentials | CC-CRY-001/002, CC-CFG-011, CC-JS-007 |
| CWE-918 | SSRF | CC-INJ-009, CC-TNT-004, CC-JS-005 |
