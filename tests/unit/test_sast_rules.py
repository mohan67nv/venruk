"""
Unit tests for Phase 2 SAST Scanner rules:
- SQL Injection detection
- Command Injection detection
- Hardcoded Credentials detection
"""
import pytest

from codecto.parsers.python_ast import PythonAstParser
from codecto.scanners.sast.rules.injection import check_sql_injection, check_command_injection
from codecto.scanners.sast.rules.hardcoded import check_hardcoded_credentials


SQL_INJECTION_CODE = '''
import sqlite3

def get_user_safe(user_id):
    conn = sqlite3.connect("db")
    cursor = conn.cursor()
    # Safe: parameterized query
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))

def get_user_unsafe_fstring(user_id):
    conn = sqlite3.connect("db")
    cursor = conn.cursor()
    # Unsafe: f-string
    cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")

def get_user_unsafe_format(user_id):
    conn = sqlite3.connect("db")
    cursor = conn.cursor()
    # Unsafe: .format()
    cursor.execute("SELECT * FROM users WHERE id = {}".format(user_id))

def get_user_unsafe_modulo(user_id):
    conn = sqlite3.connect("db")
    cursor = conn.cursor()
    # Unsafe: % formatting
    cursor.execute("SELECT * FROM users WHERE id = %s" % user_id)
'''

CMD_INJECTION_CODE = '''
import os
import subprocess

def safe_cmd():
    # Safe: constant string
    os.system("ls -la")

def unsafe_cmd(user_input):
    # Unsafe: dynamic input
    os.system(user_input)

def unsafe_popen(user_input):
    # Unsafe: dynamic popen
    subprocess.Popen(user_input, shell=True)

def unsafe_eval(expr):
    # Unsafe: eval
    result = eval(expr)
    return result
'''

HARDCODED_CREDS_CODE = '''
# Hardcoded credentials
password = "super_secret_pass123"
api_key = "sk-AAAABBBBCCCCDDDD"
token = "my-github-token-xyz"

# These should NOT be flagged
empty_pass = ""
dummy_token = "xxx"
password_input = get_password_from_user()
'''

SAFE_CREDS_CODE = '''
import os

# Safe: loaded from env var
password = os.environ.get("DB_PASSWORD")
api_key = os.getenv("API_KEY")
token = config["token"]
'''


class TestSQLInjection:
    def setup_method(self):
        self.parser = PythonAstParser()

    def test_fstring_execute_flagged(self):
        root = self.parser.parse(SQL_INJECTION_CODE, "test.py")
        findings = check_sql_injection(self.parser, root, "test.py", "sast")
        rule_ids = [f.rule_id for f in findings]
        assert "SAST-SQLI-001" in rule_ids

    def test_format_execute_flagged(self):
        root = self.parser.parse(SQL_INJECTION_CODE, "test.py")
        findings = check_sql_injection(self.parser, root, "test.py", "sast")
        assert len(findings) >= 2  # At least format and fstring

    def test_parameterized_query_not_flagged(self):
        safe_code = '''
def get_user_safe(user_id):
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
'''
        root = self.parser.parse(safe_code, "test.py")
        findings = check_sql_injection(self.parser, root, "test.py", "sast")
        assert len(findings) == 0


class TestCommandInjection:
    def setup_method(self):
        self.parser = PythonAstParser()

    def test_dynamic_os_system_flagged(self):
        root = self.parser.parse(CMD_INJECTION_CODE, "test.py")
        findings = check_command_injection(self.parser, root, "test.py", "sast")
        rule_ids = [f.rule_id for f in findings]
        assert "SAST-CMD-001" in rule_ids

    def test_eval_flagged(self):
        root = self.parser.parse(CMD_INJECTION_CODE, "test.py")
        findings = check_command_injection(self.parser, root, "test.py", "sast")
        assert len(findings) >= 1

    def test_constant_os_system_not_flagged(self):
        safe_code = 'import os\nos.system("ls -la")\n'
        root = self.parser.parse(safe_code, "test.py")
        findings = check_command_injection(self.parser, root, "test.py", "sast")
        assert len(findings) == 0


class TestHardcodedCredentials:
    def setup_method(self):
        self.parser = PythonAstParser()

    def test_hardcoded_password_flagged(self):
        root = self.parser.parse(HARDCODED_CREDS_CODE, "test.py")
        findings = check_hardcoded_credentials(self.parser, root, "test.py", "sast")
        names = [f.description for f in findings]
        assert any("password" in n for n in names)

    def test_hardcoded_api_key_flagged(self):
        root = self.parser.parse(HARDCODED_CREDS_CODE, "test.py")
        findings = check_hardcoded_credentials(self.parser, root, "test.py", "sast")
        names = [f.description for f in findings]
        assert any("api_key" in n for n in names)

    def test_empty_password_not_flagged(self):
        code = 'empty_pass = ""\n'
        root = self.parser.parse(code, "test.py")
        findings = check_hardcoded_credentials(self.parser, root, "test.py", "sast")
        assert len(findings) == 0

    def test_env_var_not_flagged(self):
        root = self.parser.parse(SAFE_CREDS_CODE, "test.py")
        findings = check_hardcoded_credentials(self.parser, root, "test.py", "sast")
        assert len(findings) == 0
