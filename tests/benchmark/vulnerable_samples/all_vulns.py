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


# --- SAST-SQLI-001 ---

def sqli_fstring(user_id):              # EXPECT: SAST-SQLI-001
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")

def sqli_percent(user_id):              # EXPECT: SAST-SQLI-001
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = %s" % user_id)

def sqli_format(user_id):               # EXPECT: SAST-SQLI-001
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = {}".format(user_id))

def sqli_concat(user_id):               # EXPECT: SAST-SQLI-001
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

def cmd_os_system_dynamic(user_input):  # EXPECT: SAST-CMD-001
    os.system(user_input)

def cmd_os_system_shell_true(path):     # EXPECT: SAST-CMD-002
    subprocess.run(path, shell=True)

def cmd_subprocess_popen_dynamic(cmd):  # EXPECT: SAST-CMD-001
    subprocess.Popen(cmd)

def cmd_subprocess_shell_true(cmd):     # EXPECT: SAST-CMD-002
    subprocess.call(cmd, shell=True)

def cmd_eval_dynamic(expr):             # EXPECT: SAST-CMD-003
    return eval(expr)

def cmd_exec_dynamic(code):             # EXPECT: SAST-CMD-003
    exec(code)

def cmd_safe_constant():                # SAFE
    os.system("ls -la")

def cmd_subprocess_safe(filename):      # SAFE (list, shell=False)
    subprocess.run(["ls", "-la", filename], shell=False)


# ===========================================================================
# PATH TRAVERSAL (SAST-PATH-*)
# ===========================================================================

def path_open_variable(user_path):      # EXPECT: SAST-PATH-001
    with open(user_path) as f:
        return f.read()

def path_open_safe():                   # SAFE
    with open("/etc/hostname") as f:
        return f.read()

def path_join_variable(user_dir):       # EXPECT: SAST-PATH-002
    return os.path.join(user_dir, "data.txt")

def path_safe_join(base, filename):     # SAFE (not using user root)
    return os.path.join("/var/data", filename)


# ===========================================================================
# SSRF (SAST-SSRF-*)
# ===========================================================================

def ssrf_requests_get_variable(url):    # EXPECT: SAST-SSRF-001
    import requests
    return requests.get(url)

def ssrf_requests_post_fstring(host):   # EXPECT: SAST-SSRF-001
    import requests
    return requests.post(f"http://{host}/api")

def ssrf_safe_hardcoded():              # SAFE
    import requests
    return requests.get("https://api.example.com/data")


# ===========================================================================
# INSECURE DESERIALIZATION (SAST-DESER-*)
# ===========================================================================

def deser_pickle_loads(data):           # EXPECT: SAST-DESER-001
    return pickle.loads(data)

def deser_pickle_load(f):               # EXPECT: SAST-DESER-001
    return pickle.load(f)

def deser_yaml_load_unsafe(data):       # EXPECT: SAST-DESER-002
    return yaml.load(data)

def deser_yaml_load_no_loader(data):    # EXPECT: SAST-DESER-002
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

def xxe_elementtree_dynamic(xml_data):  # EXPECT: SAST-XXE-001
    return ET.fromstring(xml_data)

def xxe_elementtree_parse(filepath):    # EXPECT: SAST-XXE-001
    return ET.parse(filepath)

def xxe_safe_defusedxml(xml_data):      # SAFE  (defusedxml not imported here, this still fires — intentional)
    # Note: would be safe only if defusedxml is imported in the same module
    pass


# ===========================================================================
# OPEN REDIRECT (SAST-REDIR-*)
# ===========================================================================

def redirect_dynamic(redirect_url):    # EXPECT: SAST-REDIR-001
    from flask import redirect as flask_redirect
    return flask_redirect(redirect_url)

def redirect_safe_hardcoded():          # SAFE
    from flask import redirect as flask_redirect
    return flask_redirect("/dashboard")


# ===========================================================================
# HARDCODED CREDENTIALS (SAST-HARDCODED-*)
# ===========================================================================

password = "super_secret_123"           # EXPECT: SAST-HARDCODED-001
api_key = "sk-12345abcde67890fghij"     # EXPECT: SAST-HARDCODED-001
db_password = "prod_db_password_2024"   # EXPECT: SAST-HARDCODED-001

safe_message = "hello world"            # SAFE  (not a credential keyword)
test_token = "dummy"                    # SAFE  (placeholder value)

def connect_with_hardcoded():           # EXPECT: SAST-HARDCODED-002
    import psycopg2
    return psycopg2.connect(password="hardcoded_prod_pass")

def connect_from_env():                 # SAFE
    import psycopg2
    return psycopg2.connect(password=os.environ.get("DB_PASSWORD"))


# ===========================================================================
# WEAK CRYPTOGRAPHY (SAST-CRYPTO-*)
# ===========================================================================

def weak_hash_md5(data):                # EXPECT: SAST-CRYPTO-001
    return hashlib.md5(data).hexdigest()

def weak_hash_sha1(data):               # EXPECT: SAST-CRYPTO-001
    return hashlib.sha1(data).hexdigest()

def strong_hash_sha256(data):           # SAFE
    return hashlib.sha256(data).hexdigest()

def strong_hash_sha3(data):             # SAFE
    return hashlib.sha3_256(data).hexdigest()
