#!/usr/bin/env python3
"""Offline AST-based security auditor for Seafile seahub_settings.py."""
import argparse, ast, json, sys
from pathlib import Path

def _safe_eval(node):
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = _safe_eval(node.left), _safe_eval(node.right)
        if isinstance(left, str) and isinstance(right, str):
            return left + right
        return None
    try:
        return ast.literal_eval(node)
    except Exception:
        return None

def _is_nonempty_str(v) -> bool:
    return isinstance(v, str) and bool(v.strip())

def audit_python_text(text: str):
    tree = ast.parse(text)
    assigns = {}
    db_sub_passwords = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            val = _safe_eval(node.value)
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    assigns[tgt.id] = (val, node.lineno)
                elif isinstance(tgt, ast.Subscript):
                    # DATABASES["default"] = {"PASSWORD": "..."}
                    if isinstance(tgt.value, ast.Name) and tgt.value.id == "DATABASES":
                        db_key = _safe_eval(tgt.slice)
                        if isinstance(val, dict) and _is_nonempty_str(val.get("PASSWORD")):
                            db_sub_passwords.append((str(db_key or "default"), node.lineno))
                    # DATABASES["default"]["PASSWORD"] = "..."
                    elif isinstance(tgt.value, ast.Subscript) and isinstance(tgt.value.value, ast.Name) and tgt.value.value.id == "DATABASES":
                        db_key = _safe_eval(tgt.value.slice)
                        field_key = _safe_eval(tgt.slice)
                        if field_key == "PASSWORD" and _is_nonempty_str(val):
                            db_sub_passwords.append((str(db_key or "default"), node.lineno))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            assigns[node.target.id] = (_safe_eval(node.value), node.lineno)

    findings = []
    if assigns.get("DEBUG", (False, 0))[0] is True:
        findings.append({"rule": "SEA-001", "severity": "CRITICAL", "line": assigns["DEBUG"][1],
                         "message": "DEBUG = True exposes stack traces and internal settings in production."})

    if "SECRET_KEY" in assigns:
        sk, ln = assigns["SECRET_KEY"]
        if isinstance(sk, str) and (len(sk) < 32 or any(w in sk.lower() for w in ("changeme", "secret", "default", "example"))):
            findings.append({"rule": "SEA-002", "severity": "CRITICAL", "line": ln,
                             "message": "Weak or default SECRET_KEY; generate >= 40 random characters."})

    for key, rule in (("CSRF_COOKIE_SECURE", "SEA-003"), ("SESSION_COOKIE_SECURE", "SEA-004")):
        if assigns.get(key, (None, 0))[0] is False:
            findings.append({"rule": rule, "severity": "HIGH", "line": assigns[key][1],
                             "message": f"{key} = False permits cookies over plaintext HTTP."})

    for key, rule in (("SERVICE_URL", "SEA-005"), ("FILE_SERVER_ROOT", "SEA-006")):
        if key in assigns:
            u, ln = assigns[key]
            if isinstance(u, str) and u.lower().startswith("http://"):
                findings.append({"rule": rule, "severity": "HIGH", "line": ln,
                                 "message": f"{key} uses plaintext http://; switch to https://."})

    if "ALLOWED_HOSTS" in assigns:
        ah, ln = assigns["ALLOWED_HOSTS"]
        if isinstance(ah, (list, tuple, set)) and "*" in ah:
            findings.append({"rule": "SEA-007", "severity": "HIGH", "line": ln,
                             "message": "ALLOWED_HOSTS contains '*' (Host header injection risk)."})

    if assigns.get("ENABLE_SIGNUP", (False, 0))[0] is True and assigns.get("ACTIVATE_AFTER_REGISTRATION", (True, 0))[0] is True:
        findings.append({"rule": "SEA-008", "severity": "MEDIUM", "line": assigns["ENABLE_SIGNUP"][1],
                         "message": "Open signup with automatic activation (ENABLE_SIGNUP=True without admin approval)."})

    if assigns.get("ENABLE_TWO_FACTOR_AUTH", (None, 0))[0] is False:
        findings.append({"rule": "SEA-009", "severity": "MEDIUM", "line": assigns["ENABLE_TWO_FACTOR_AUTH"][1],
                         "message": "Two-factor authentication is explicitly disabled."})

    if "DATABASES" in assigns:
        dbs, ln = assigns["DATABASES"]
        if isinstance(dbs, dict):
            for db_name, cfg in dbs.items():
                if isinstance(cfg, dict) and _is_nonempty_str(cfg.get("PASSWORD")):
                    findings.append({"rule": "SEA-010", "severity": "HIGH", "line": ln,
                                     "message": f"DATABASES['{db_name}']['PASSWORD'] is hardcoded; load via os.environ."})
    for db_name, ln in db_sub_passwords:
        findings.append({"rule": "SEA-010", "severity": "HIGH", "line": ln,
                         "message": f"DATABASES['{db_name}']['PASSWORD'] is hardcoded via subscript mutation; load via os.environ."})

    return findings

def self_test():
    bad = """
DEBUG = True
SECRET_KEY = "changeme-short"
CSRF_COOKIE_SECURE = False
SESSION_COOKIE_SECURE = False
SERVICE_URL = "http://cloud.example.com"
FILE_SERVER_ROOT = "http://cloud.example.com/seafhttp"
ALLOWED_HOSTS = ["*"]
ENABLE_SIGNUP = True
ACTIVATE_AFTER_REGISTRATION = True
ENABLE_TWO_FACTOR_AUTH = False
DATABASES = {
    "default": {"ENGINE": "django.db.backends.mysql", "USER": "seafile", "PASSWORD": "plain_db_password"}
}
"""
    good = """
import os
# DEBUG = True  (commented out, AST ignores it)
DEBUG = False
SECRET_KEY = os.environ["SEAFILE_SECRET_KEY"]
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_SECURE = True
SERVICE_URL = "https://cloud.example.com"
FILE_SERVER_ROOT = "https://cloud.example.com/seafhttp"
ALLOWED_HOSTS = ["cloud.example.com"]
ENABLE_SIGNUP = False
ENABLE_TWO_FACTOR_AUTH = True
DATABASES = {
    "default": {"ENGINE": "django.db.backends.mysql", "USER": "seafile", "PASSWORD": os.environ["DB_PASS"]}
}
"""
    fb = audit_python_text(bad)
    rb = {f["rule"] for f in fb}
    for i in range(1, 11):
        code = f"SEA-{i:03d}"
        assert code in rb, f"Missing {code} in {rb}"
    fg = audit_python_text(good)
    assert len(fg) == 0, f"Expected 0 findings on secure config, got {fg}"
    # V3 regression checks: nested if block, BinOp concat, set ALLOWED_HOSTS, subscript DATABASES mutation
    fv3 = audit_python_text("""
if True:
    DEBUG = True
    SERVICE_URL = "http://" + "cloud.example.com"
    ALLOWED_HOSTS = {"*"}
    DATABASES["default"]["PASSWORD"] = "hardcoded_sub"
""")
    rv3 = {f["rule"] for f in fv3}
    for r in ("SEA-001", "SEA-005", "SEA-007", "SEA-010"):
        assert r in rv3, f"V3 regression missing {r}: {fv3}"
    print(f"SEAFILE AUDITOR SELF-TEST PASS: insecure={len(fb)} findings, secure=0 findings, v3_edge=PASS")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Audit Seafile seahub_settings.py")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.file:
        self_test()
    else:
        res = audit_python_text(Path(args.file).read_text(encoding="utf-8"))
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            for f in res:
                print(f"[{f['severity']}] {f['rule']} (line {f['line']}): {f['message']}")
        sys.exit(1 if res else 0)
