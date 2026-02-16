# CodeCTO SAST Benchmark — Intentionally Vulnerable Samples
#
# IMPORTANT: This file contains intentionally insecure code for testing ONLY.
# It must NEVER be deployed or executed against real databases/systems.
#
# Each function is labelled with the expected rule ID that should fire.
# Safe counterparts (no finding expected) are included to test precision.
#
# Format of expected-findings comments:
#   # EXPECT: RULE-ID [, RULE-ID ...]  — CodeCTO should emit these rule IDs
#   # SAFE                             — no finding expected
#
# ===========================================================================
# SQL INJECTION (SAST-SQLI-*)
# ===========================================================================

import ast
import hashlib
import os
import pickle
import sqlite3
import subprocess
import xml.etree.ElementTree as ET
import yaml


# --- CC-INJ-001 ---

def sqli_fstring(user_id):              # EXPECT: CC-INJ-001
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")

def sqli_percent(user_id):              # EXPECT: CC-INJ-001
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = %s" % user_id)

def sqli_format(user_id):               # EXPECT: CC-INJ-001
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = {}".format(user_id))

def sqli_concat(user_id):               # EXPECT: CC-INJ-001
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = " + str(user_id))

def sqli_safe_parameterized(user_id):   # SAFE
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))


# ===========================================================================
# COMMAND INJECTION (SAST-CMD-*)
# ===========================================================================

def cmd_os_system_dynamic(user_input):  # EXPECT: CC-INJ-004
    os.system(user_input)

def cmd_os_system_shell_true(path):     # EXPECT: CC-INJ-005
    subprocess.run(path, shell=True)

def cmd_subprocess_popen_dynamic(cmd):  # EXPECT: CC-INJ-004
    subprocess.Popen(cmd)

def cmd_subprocess_shell_true(cmd):     # EXPECT: CC-INJ-005
    subprocess.call(cmd, shell=True)

def cmd_eval_dynamic(expr):             # EXPECT: CC-INJ-006
    return eval(expr)

def cmd_exec_dynamic(code):             # EXPECT: CC-INJ-006
    exec(code)

def cmd_safe_constant():                # SAFE
    os.system("ls -la")

def cmd_subprocess_safe(filename):      # SAFE (list, shell=False)
    subprocess.run(["ls", "-la", filename], shell=False)


# ===========================================================================
# PATH TRAVERSAL (SAST-PATH-*)
# ===========================================================================

def path_open_variable(user_path):      # EXPECT: CC-INJ-007
    with open(user_path) as f:
        return f.read()

def path_open_safe():                   # SAFE
    with open("/etc/hostname") as f:
        return f.read()

def path_join_variable(user_dir):       # EXPECT: CC-INJ-008
    return os.path.join(user_dir, "data.txt")

def path_safe_join(base, filename):     # SAFE (not using user root)
    return os.path.join("/var/data", filename)


# ===========================================================================
# SSRF (SAST-SSRF-*)
# ===========================================================================

def ssrf_requests_get_variable(url):    # EXPECT: CC-INJ-009
    import requests
    return requests.get(url)

def ssrf_requests_post_fstring(host):   # EXPECT: CC-INJ-009
    import requests
    return requests.post(f"http://{host}/api")

def ssrf_safe_hardcoded():              # SAFE
    import requests
    return requests.get("https://api.example.com/data")


# ===========================================================================
# INSECURE DESERIALIZATION (SAST-DESER-*)
# ===========================================================================

def deser_pickle_loads(data):           # EXPECT: CC-INJ-011
    return pickle.loads(data)

def deser_pickle_load(f):               # EXPECT: CC-INJ-011
    return pickle.load(f)

def deser_yaml_load_unsafe(data):       # EXPECT: CC-INJ-012
    return yaml.load(data)

def deser_yaml_load_no_loader(data):    # EXPECT: CC-INJ-012
    return yaml.load(data, Loader=None)

def deser_yaml_safe_load(data):         # SAFE
    return yaml.safe_load(data)

def deser_yaml_safe_loader(data):       # SAFE
    return yaml.load(data, Loader=yaml.SafeLoader)

def deser_json_safe(data):              # SAFE
    import json
    return json.loads(data)


# ===========================================================================
# XXE (SAST-XXE-*)
# ===========================================================================

def xxe_elementtree_dynamic(xml_data):  # EXPECT: CC-INJ-010
    return ET.fromstring(xml_data)

def xxe_elementtree_parse(filepath):    # EXPECT: CC-INJ-010
    return ET.parse(filepath)

def xxe_safe_defusedxml(xml_data):      # SAFE  (defusedxml not imported here, this still fires — intentional)
    # Note: would be safe only if defusedxml is imported in the same module
    pass


# ===========================================================================
# OPEN REDIRECT (SAST-REDIR-*)
# ===========================================================================

def redirect_dynamic(redirect_url):    # EXPECT: CC-INJ-013
    from flask import redirect as flask_redirect
    return flask_redirect(redirect_url)

def redirect_safe_hardcoded():          # SAFE
    from flask import redirect as flask_redirect
    return flask_redirect("/dashboard")


# ===========================================================================
# HARDCODED CREDENTIALS (SAST-HARDCODED-*)
# ===========================================================================

password = "super_secret_123"           # EXPECT: CC-CRY-001
api_key = "sk-12345abcde67890fghij"     # EXPECT: CC-CRY-001
db_password = "prod_db_password_2024"   # EXPECT: CC-CRY-001

safe_message = "hello world"            # SAFE  (not a credential keyword)
test_token = "dummy"                    # SAFE  (placeholder value)

def connect_with_hardcoded():           # EXPECT: CC-CRY-002
    import psycopg2
    return psycopg2.connect(password="hardcoded_prod_pass")

def connect_from_env():                 # SAFE
    import psycopg2
    return psycopg2.connect(password=os.environ.get("DB_PASSWORD"))


# ===========================================================================
# WEAK CRYPTOGRAPHY (SAST-CRYPTO-*)
# ===========================================================================

def weak_hash_md5(data):                # EXPECT: CC-CRY-003
    return hashlib.md5(data).hexdigest()

def weak_hash_sha1(data):               # EXPECT: CC-CRY-003
    return hashlib.sha1(data).hexdigest()

def strong_hash_sha256(data):           # SAFE
    return hashlib.sha256(data).hexdigest()

def strong_hash_sha3(data):             # SAFE
    return hashlib.sha3_256(data).hexdigest()
