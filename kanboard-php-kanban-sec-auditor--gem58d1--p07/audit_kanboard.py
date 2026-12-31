#!/usr/bin/env python3
"""Kanboard config.php Security Auditor."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

WEAK_PASSWORDS = {"", "kanboard", "password", "admin", "root", "changeme", "secret", "123456"}


def strip_php_comments(text: str) -> str:
    """Remove PHP //, #, and /* ... */ comments while preserving strings and line numbers."""
    out: List[str] = []
    i = 0
    n = len(text)
    in_str = None
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == in_str:
                in_str = None
            i += 1
            continue
        if ch in ("'", '"'):
            in_str = ch
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == "#":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                if text[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def parse_php_defines(text: str) -> Dict[str, Tuple[int, str]]:
    clean = strip_php_comments(text)
    defines: Dict[str, Tuple[int, str]] = {}
    pat = re.compile(
        r"""define\s*\(\s*['"]([A-Z][A-Z0-9_]*)['"]\s*,\s*('(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|[^;)]+?)\s*\)""",
        re.MULTILINE,
    )
    for m in pat.finditer(clean):
        lineno = clean[: m.start()].count("\n") + 1
        key = m.group(1)
        raw_val = m.group(2).strip()
        if len(raw_val) >= 2 and raw_val[0] == raw_val[-1] and raw_val[0] in ("'", '"'):
            q = raw_val[0]
            val = raw_val[1:-1].replace("\\" + q, q).replace("\\\\", "\\")
        else:
            val = raw_val
        defines[key] = (lineno, val)
    return defines


def is_true(val: str) -> bool:
    return val.strip().lower() in {"true", "1"}


def is_false(val: str) -> bool:
    return val.strip().lower() in {"false", "0"}


def audit_config(text: str) -> List[Dict[str, object]]:
    defs = parse_php_defines(text)
    findings: List[Dict[str, object]] = []

    def add(rule_id: str, severity: str, key: str, line: int, message: str, remediation: str) -> None:
        findings.append({
            "rule_id": rule_id,
            "severity": severity,
            "key": key,
            "line": line,
            "message": message,
            "remediation": remediation,
        })

    if "DEBUG" in defs and is_true(defs["DEBUG"][1]):
        add(
            "KB-001", "HIGH", "DEBUG", defs["DEBUG"][0],
            "DEBUG is set to true, exposing SQL queries and diagnostic traces.",
            "Set define('DEBUG', false); in production.",
        )

    if "PLUGIN_INSTALLER" in defs and is_true(defs["PLUGIN_INSTALLER"][1]):
        add(
            "KB-002", "HIGH", "PLUGIN_INSTALLER", defs["PLUGIN_INSTALLER"][0],
            "PLUGIN_INSTALLER is enabled; allows installing arbitrary PHP code from the web UI.",
            "Set define('PLUGIN_INSTALLER', false); and deploy vetted plugins via filesystem.",
        )

    if "ENABLE_HSTS" in defs and is_false(defs["ENABLE_HSTS"][1]):
        add(
            "KB-003", "MEDIUM", "ENABLE_HSTS", defs["ENABLE_HSTS"][0],
            "ENABLE_HSTS is disabled, weakening downgrade protection.",
            "Set define('ENABLE_HSTS', true); behind HTTPS.",
        )

    if "ENABLE_XFRAME" in defs and is_false(defs["ENABLE_XFRAME"][1]):
        add(
            "KB-004", "MEDIUM", "ENABLE_XFRAME", defs["ENABLE_XFRAME"][0],
            "ENABLE_XFRAME is disabled, allowing clickjacking via iframe embedding.",
            "Set define('ENABLE_XFRAME', true); unless strictly required.",
        )

    db_driver = defs.get("DB_DRIVER", (0, "sqlite"))[1].lower()
    if db_driver in {"mysql", "postgres"}:
        db_pw = defs.get("DB_PASSWORD", (0, ""))
        if db_pw[1].lower() in WEAK_PASSWORDS or len(db_pw[1]) < 12:
            add(
                "KB-005", "CRITICAL", "DB_PASSWORD", db_pw[0],
                f"DB_PASSWORD for '{db_driver}' is missing, default, or weak (length={len(db_pw[1])}).",
                "Set DB_PASSWORD to a random secret with >= 16 characters.",
            )

    if "REVERSE_PROXY_AUTH" in defs and is_true(defs["REVERSE_PROXY_AUTH"][1]):
        hdr = defs.get("REVERSE_PROXY_USER_HEADER", (0, ""))
        if not hdr[1].strip():
            add(
                "KB-006", "HIGH", "REVERSE_PROXY_AUTH", defs["REVERSE_PROXY_AUTH"][0],
                "REVERSE_PROXY_AUTH is enabled without an explicit REVERSE_PROXY_USER_HEADER.",
                "Explicitly define REVERSE_PROXY_USER_HEADER and restrict Kanboard to loopback behind the proxy.",
            )

    for bf_key in ("BRUTEFORCE_CAPTCHA", "BRUTEFORCE_LOCKDOWN"):
        if bf_key in defs:
            try:
                if int(defs[bf_key][1]) <= 0:
                    add(
                        "KB-007", "HIGH", bf_key, defs[bf_key][0],
                        f"{bf_key} is set to {defs[bf_key][1]}, disabling login brute-force protection.",
                        f"Set {bf_key} to a positive threshold (e.g., 3 for CAPTCHA, 6 for LOCKDOWN).",
                    )
            except ValueError:
                pass

    return findings


def run_self_test() -> None:
    insecure_php = """<?php
    define('DEBUG', true);
    define('PLUGIN_INSTALLER', true);
    define('ENABLE_HSTS', false);
    define('ENABLE_XFRAME', false);
    define('DB_DRIVER', 'postgres');
    define('DB_PASSWORD', 'kanboard');
    define('REVERSE_PROXY_AUTH', true);
    define('BRUTEFORCE_LOCKDOWN', 0);
    """
    bad = audit_config(insecure_php)
    bad_ids = {f["rule_id"] for f in bad}
    expected = {"KB-001", "KB-002", "KB-003", "KB-004", "KB-005", "KB-006", "KB-007"}
    assert expected.issubset(bad_ids), f"Missing rules: {expected - bad_ids}"

    secure_php = """<?php
    // define('DEBUG', true);  <-- commented out must be ignored
    /* define('PLUGIN_INSTALLER', true); */
    define('DEBUG', false);
    define('PLUGIN_INSTALLER', false);
    define('ENABLE_HSTS', true);
    define('ENABLE_XFRAME', true);
    define('DB_DRIVER', 'postgres');
    define('DB_PASSWORD', 'X7#mP2!qL9$vK4@zR8&wT');
    define('BRUTEFORCE_CAPTCHA', 3);
    define('BRUTEFORCE_LOCKDOWN', 6);
    """
    good = audit_config(secure_php)
    assert good == [], f"Expected 0 findings on secure PHP config, got: {good}"
    print(f"KANBOARD SELF-TEST PASS: insecure_findings={len(bad)}, secure_findings=0")


def main() -> int:
    parser = argparse.ArgumentParser(description="Kanboard config.php Security Auditor")
    parser.add_argument("file", nargs="?", help="Path to Kanboard config.php")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in unit tests")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.file:
        parser.error("Provide a file path or --self-test")
    text = Path(args.file).read_text(encoding="utf-8")
    findings = audit_config(text)
    if args.json:
        print(json.dumps({"file": args.file, "count": len(findings), "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}) {f['key']}: {f['message']}")
        if not findings:
            print("PASS: 0 security findings.")
    return 1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
