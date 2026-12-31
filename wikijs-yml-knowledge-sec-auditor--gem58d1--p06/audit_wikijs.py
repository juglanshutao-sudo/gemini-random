#!/usr/bin/env python3
"""Wiki.js config.yml Security Auditor."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

LOOPBACK_IPS = {"127.0.0.1", "::1", "localhost"}
WEAK_DB_PASS = {"", "wikijsrocks", "wikijs", "postgres", "password", "admin", "changeme", "root", "123456"}


def strip_yaml_comment(val: str) -> str:
    val = val.strip()
    if not val:
        return ""
    if val[0] in ("'", '"'):
        q = val[0]
        out = []
        i = 1
        while i < len(val):
            ch = val[i]
            if ch == "\\" and q == '"' and i + 1 < len(val):
                out.append(val[i + 1])
                i += 2
                continue
            if ch == q:
                return "".join(out)
            out.append(ch)
            i += 1
        return "".join(out)
    m = re.search(r"(?:^|\s)#", val)
    if m:
        val = val[: m.start()]
    return val.strip()


def parse_simple_yaml(text: str) -> Dict[str, Tuple[int, str]]:
    """Indentation-aware flat-path YAML parser for Wiki.js config.yml."""
    result: Dict[str, Tuple[int, str]] = {}
    stack: List[Tuple[int, str]] = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        content = raw.strip()
        if content.startswith("- "):
            continue
        if ":" not in content:
            continue
        k, v = content.split(":", 1)
        key = k.strip().strip('"').strip("'")
        val = strip_yaml_comment(v)
        while stack and stack[-1][0] >= indent:
            stack.pop()
        path = ".".join([s[1] for s in stack] + [key])
        if val == "":
            stack.append((indent, key))
        else:
            result[path] = (lineno, val)
    return result


def is_true(val: str) -> bool:
    return val.strip().lower() in {"true", "yes", "1", "on"}


def is_false(val: str) -> bool:
    return val.strip().lower() in {"false", "no", "0", "off"}


def audit_config(text: str) -> List[Dict[str, object]]:
    cfg = parse_simple_yaml(text)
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

    bind_ip = cfg.get("bindIP", (0, "0.0.0.0"))
    ssl_enabled = cfg.get("ssl.enabled", (0, "false"))
    db_type = cfg.get("db.type", (0, "postgres"))[1].lower()
    db_host = cfg.get("db.host", (0, "localhost"))
    db_pass = cfg.get("db.pass", (0, ""))
    db_ssl = cfg.get("db.ssl", (0, "false"))

    if bind_ip[1].lower() not in LOOPBACK_IPS and is_false(ssl_enabled[1]):
        add(
            "WJ-001", "HIGH", "ssl.enabled", ssl_enabled[0] or bind_ip[0],
            f"Wiki.js binds to non-loopback '{bind_ip[1]}' with ssl.enabled=false.",
            "Enable ssl.enabled: true or bindIP: 127.0.0.1 behind a TLS reverse proxy.",
        )

    if db_type != "sqlite":
        if "db.pass" not in cfg or db_pass[1].lower() in WEAK_DB_PASS or len(db_pass[1]) < 12:
            add(
                "WJ-002", "CRITICAL", "db.pass", db_pass[0],
                f"Database password for '{db_type}' is missing, default, or weak (length={len(db_pass[1])}).",
                "Set db.pass to a unique secret with >= 16 characters.",
            )

        if db_host[1].lower() not in LOOPBACK_IPS and is_false(db_ssl[1]):
            add(
                "WJ-003", "HIGH", "db.ssl", db_ssl[0] or db_host[0],
                f"Remote database host '{db_host[1]}' connects without db.ssl enabled.",
                "Set db.ssl: true and configure CA verification for remote DB connections.",
            )

    if is_true(ssl_enabled[1]) and cfg.get("ssl.provider", (0, ""))[1].lower() == "custom":
        if not cfg.get("ssl.key", (0, ""))[1] or not cfg.get("ssl.cert", (0, ""))[1]:
            add(
                "WJ-004", "HIGH", "ssl.provider", cfg["ssl.provider"][0],
                "ssl.provider is 'custom' without both ssl.key and ssl.cert paths.",
                "Specify valid ssl.key and ssl.cert file paths.",
            )

    log_level = cfg.get("logLevel", (0, "info"))
    if log_level[1].lower() in {"debug", "silly", "verbose"}:
        add(
            "WJ-005", "MEDIUM", "logLevel", log_level[0],
            f"logLevel is '{log_level[1]}', which can record sensitive tokens or queries.",
            "Set logLevel: info or warn in production.",
        )

    if "ha" in cfg and is_true(cfg["ha"][1]):
        if "bindIP" in cfg and bind_ip[1] in {"0.0.0.0", "::"} and is_false(ssl_enabled[1]):
            add(
                "WJ-006", "MEDIUM", "ha", cfg["ha"][0],
                "High-availability mode enabled while HTTP listener is exposed on wildcard bindIP without TLS.",
                "Restrict bindIP to private/loopback interface behind TLS load balancer.",
            )

    return findings


def run_self_test() -> None:
    insecure_yml = """
    port: 3000
    bindIP: 0.0.0.0
    db:
      type: postgres
      host: db.internal.example.com
      port: 5432
      user: wikijs
      pass: "wikijsrocks" # default from sample
      db: wiki
      ssl: false
    ssl:
      enabled: false
    logLevel: debug
    ha: true
    """
    bad = audit_config(insecure_yml)
    bad_ids = {f["rule_id"] for f in bad}
    expected = {"WJ-001", "WJ-002", "WJ-003", "WJ-005", "WJ-006"}
    assert expected.issubset(bad_ids), f"Missing rules: {expected - bad_ids}"

    custom_ssl_missing = """
    bindIP: 0.0.0.0
    db:
      type: sqlite
      storage: /data/wiki.sqlite
    ssl:
      enabled: true
      provider: custom
      key: /etc/ssl/wiki.key
    """
    c_bad = audit_config(custom_ssl_missing)
    assert any(f["rule_id"] == "WJ-004" for f in c_bad), f"Expected WJ-004, got {c_bad}"

    secure_yml = """
    port: 3000
    bindIP: 127.0.0.1
    db:
      type: postgres
      host: db.internal.example.com
      port: 5432
      user: wikijs
      pass: "Q9#kL2!pM7$vX4@zN8&rT" # strong secret with # inside quotes
      db: wiki
      ssl: true
    ssl:
      enabled: false
    logLevel: info
    """
    good = audit_config(secure_yml)
    assert good == [], f"Expected 0 findings on secure YAML, got: {good}"
    print(f"WIKIJS SELF-TEST PASS: insecure_findings={len(bad)}, custom_ssl_findings={len(c_bad)}, secure_findings=0")


def main() -> int:
    parser = argparse.ArgumentParser(description="Wiki.js config.yml Security Auditor")
    parser.add_argument("file", nargs="?", help="Path to Wiki.js config.yml")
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
