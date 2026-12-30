#!/usr/bin/env python3
"""Apache Superset superset_config.py AST-based static security auditor (V3 hardened)."""
import argparse, ast, json
from pathlib import Path

def is_safe_env_call(node) -> bool:
    # Reject hardcoded non-empty default fallbacks in os.environ.get(k, "default") / os.getenv(k, "default")
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute) and node.value.attr == "environ":
        return True
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        is_get = (isinstance(node.func.value, ast.Attribute) and node.func.value.attr == "environ" and node.func.attr == "get")
        is_getenv = (isinstance(node.func.value, ast.Name) and node.func.value.id == "os" and node.func.attr == "getenv")
        if is_get or is_getenv:
            if len(node.args) >= 2:
                d = node.args[1]
                if not (isinstance(d, ast.Constant) and (d.value is None or d.value == "")):
                    return False
            for kw in node.keywords:
                if kw.arg == "default":
                    d = kw.value
                    if not (isinstance(d, ast.Constant) and (d.value is None or d.value == "")):
                        return False
            return True
    return False

def audit_superset(text: str):
    findings = []
    def add(rule, sev, msg, line=0):
        findings.append({"rule": rule, "severity": sev, "message": msg, "line": line})
    try:
        tree = ast.parse(text)
    except SyntaxError as e:
        add("SUP-SYN-01", "HIGH", f"SyntaxError parsing superset_config.py: {e}", getattr(e, "lineno", 0) or 0)
        return findings

    assigns, all_assigns = {}, {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    assigns[t.id] = (node.value, node.lineno)
                    all_assigns.setdefault(t.id, []).append((node.value, node.lineno))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            assigns[node.target.id] = (node.value, node.lineno)
            all_assigns.setdefault(node.target.id, []).append((node.value, node.lineno))

    # SUP-SEC-01: SECRET_KEY missing, hardcoded, or env-call with hardcoded fallback
    if "SECRET_KEY" not in all_assigns:
        add("SUP-SEC-01", "CRITICAL", "SECRET_KEY is not set; Superset falls back to insecure default", 0)
    else:
        for val, ln in all_assigns["SECRET_KEY"]:
            if not is_safe_env_call(val):
                add("SUP-SEC-01", "CRITICAL", "SECRET_KEY is hardcoded or has a hardcoded fallback default", ln)

    # SUP-SEC-02: SQLALCHEMY_DATABASE_URI inline credentials
    for val, ln in all_assigns.get("SQLALCHEMY_DATABASE_URI", []):
        if isinstance(val, ast.Constant) and isinstance(val.value, str) and "://" in val.value and "@" in val.value:
            add("SUP-SEC-02", "HIGH", "SQLALCHEMY_DATABASE_URI contains inline credentials; use environment variables", ln)

    # SUP-CSRF-01
    if "WTF_CSRF_ENABLED" in assigns:
        val, ln = assigns["WTF_CSRF_ENABLED"]
        if isinstance(val, ast.Constant) and val.value is False:
            add("SUP-CSRF-01", "CRITICAL", "WTF_CSRF_ENABLED is False (CSRF protection disabled)", ln)

    # SUP-HDR-01
    if "TALISMAN_ENABLED" in assigns:
        val, ln = assigns["TALISMAN_ENABLED"]
        if isinstance(val, ast.Constant) and val.value is False:
            add("SUP-HDR-01", "HIGH", "TALISMAN_ENABLED is False (CSP/HSTS security headers disabled)", ln)

    # SUP-CK-01
    val, ln = assigns.get("SESSION_COOKIE_SECURE", (ast.Constant(False), 0))
    if not (isinstance(val, ast.Constant) and val.value is True):
        add("SUP-CK-01", "HIGH", "SESSION_COOKIE_SECURE is not explicitly set to True", ln)

    # SUP-AUTH-01
    if "PUBLIC_ROLE_LIKE" in assigns:
        val, ln = assigns["PUBLIC_ROLE_LIKE"]
        if isinstance(val, ast.Constant) and val.value:
            add("SUP-AUTH-01", "HIGH", f"PUBLIC_ROLE_LIKE is set to {val.value!r} (anonymous access enabled)", ln)

    # SUP-XSS-01: top-level ENABLE_JAVASCRIPT_CONTROLS or FEATURE_FLAGS["ENABLE_JAVASCRIPT_CONTROLS"]
    js_flagged = False
    if "ENABLE_JAVASCRIPT_CONTROLS" in assigns:
        val, ln = assigns["ENABLE_JAVASCRIPT_CONTROLS"]
        if isinstance(val, ast.Constant) and val.value is True:
            add("SUP-XSS-01", "CRITICAL", "ENABLE_JAVASCRIPT_CONTROLS is True (arbitrary JS injection risk)", ln)
            js_flagged = True
    if not js_flagged and "FEATURE_FLAGS" in assigns:
        ff, ln = assigns["FEATURE_FLAGS"]
        if isinstance(ff, ast.Dict):
            for k, v in zip(ff.keys, ff.values):
                if isinstance(k, ast.Constant) and k.value == "ENABLE_JAVASCRIPT_CONTROLS" and isinstance(v, ast.Constant) and v.value is True:
                    add("SUP-XSS-01", "CRITICAL", "FEATURE_FLAGS['ENABLE_JAVASCRIPT_CONTROLS'] is True", ln)

    # SUP-DOS-01
    if "SQL_MAX_ROW" in assigns:
        val, ln = assigns["SQL_MAX_ROW"]
        if isinstance(val, ast.Constant) and isinstance(val.value, int) and (val.value <= 0 or val.value > 500000):
            add("SUP-DOS-01", "MEDIUM", f"SQL_MAX_ROW={val.value} is unbounded or exceeds 500000", ln)

    return findings

def self_test():
    insecure = """
SECRET_KEY = os.getenv("SECRET_KEY", "changeme_fallback")
SQLALCHEMY_DATABASE_URI = "postgresql://superset:pass123@db:5432/superset"
WTF_CSRF_ENABLED = False
TALISMAN_ENABLED = False
SESSION_COOKIE_SECURE = False
PUBLIC_ROLE_LIKE = "Gamma"
FEATURE_FLAGS = {"ENABLE_JAVASCRIPT_CONTROLS": True}
SQL_MAX_ROW = 0
"""
    hardened = """
import os
SECRET_KEY: str = os.environ["SUPERSET_SECRET_KEY"]
SQLALCHEMY_DATABASE_URI = os.getenv("SUPERSET_DB_URI")
WTF_CSRF_ENABLED = True
TALISMAN_ENABLED = True
SESSION_COOKIE_SECURE = True
PUBLIC_ROLE_LIKE = None
FEATURE_FLAGS = {"ENABLE_JAVASCRIPT_CONTROLS": False}
SQL_MAX_ROW = 100000
"""
    f_in = audit_superset(insecure)
    f_ok = audit_superset(hardened)
    assert len(f_in) == 8, f"Expected 8, got {len(f_in)}: {f_in}"
    assert len(f_ok) == 0, f"Expected 0, got {len(f_ok)}: {f_ok}"
    print(f"[PASS] Superset auditor V3 self-test passed (insecure={len(f_in)}, hardened={len(f_ok)})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test: self_test()
    elif args.file: print(json.dumps(audit_superset(Path(args.file).read_text(encoding="utf-8")), indent=2))
    else: ap.print_help()
