#!/usr/bin/env python3
"""NATS Server configuration (nats-server.conf) auth, TLS & JetStream security auditor."""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List


SEV_ORDER = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SARIF_LEVEL = {"LOW": "note", "MEDIUM": "warning", "HIGH": "error", "CRITICAL": "error"}


def to_sarif(tool_name: str, findings: list, filepath: str) -> dict:
    rules = {}
    results = []
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules:
            rules[rid] = {
                "id": rid,
                "shortDescription": {"text": f["message"]},
                "properties": {"severity": f["severity"]},
            }
        results.append({
            "ruleId": rid,
            "level": SARIF_LEVEL.get(f["severity"], "warning"),
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": filepath},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0", "rules": list(rules.values())}},
            "results": results,
        }],
    }


def run_cli(tool_name: str, audit_fn, argv=None) -> int:
    parser = argparse.ArgumentParser(description=f"{tool_name} security configuration auditor")
    parser.add_argument("config_file", help="Path to configuration file to audit")
    parser.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    parser.add_argument("--fail-on", choices=["LOW", "MEDIUM", "HIGH", "CRITICAL"], default=None)
    args = parser.parse_args(argv)
    p = Path(args.config_file)
    if not p.is_file():
        print(f"Error: file not found: {args.config_file}", file=sys.stderr)
        return 2
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
        findings = audit_fn(text)
    except Exception as exc:
        print(f"Error parsing {args.config_file}: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps({"file": str(p), "findings": findings}, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(tool_name, findings, str(p)), indent=2))
    else:
        if not findings:
            print(f"[OK] {p}: no security issues detected.")
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")

    if args.fail_on:
        thresh = SEV_ORDER[args.fail_on]
        if any(SEV_ORDER.get(f["severity"], 0) >= thresh for f in findings):
            return 1
    return 0


def _strip_comments(text: str) -> List[tuple]:
    out = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        cleaned = re.sub(r"(?:#|//).*$", "", raw).strip()
        if cleaned:
            out.append((lineno, cleaned))
    return out


def audit_nats_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    lines = _strip_comments(text)
    full = "\n".join(l for _, l in lines)

    has_auth = bool(re.search(r"\b(authorization|accounts|operator|system_account)\s*[:=\{]", full))
    if not has_auth:
        findings.append({"rule_id": "NATS-AUTH-001", "severity": "CRITICAL", "line": 1, "message": "No authorization, accounts, or operator block configured; NATS server allows unauthenticated client connections."})

    for ln, line in lines:
        if re.search(r"\b(password|token)\s*[:=]\s*[\"']?(?!\$2[aby]\$)(?!\$)(?!\{\{)([^\"'\s,\}]+)", line):
            findings.append({"rule_id": "NATS-AUTH-002", "severity": "HIGH", "line": ln, "message": "Plaintext password/token detected; use bcrypt ($2a$/$2b$) hashes or NKey/JWT authentication."})
        if re.search(r"\bno_auth_user\s*[:=]", line):
            findings.append({"rule_id": "NATS-AUTH-003", "severity": "HIGH", "line": ln, "message": "no_auth_user allows anonymous client connections without credentials."})

    has_tls = bool(re.search(r"\btls\s*[:=]?\s*\{", full))
    if not has_tls:
        findings.append({"rule_id": "NATS-TLS-001", "severity": "HIGH", "line": 1, "message": "No top-level TLS block configured; client traffic is unencrypted."})
    for ln, line in lines:
        if re.search(r"\binsecure\s*[:=]\s*true\b", line, re.IGNORECASE):
            findings.append({"rule_id": "NATS-TLS-002", "severity": "CRITICAL", "line": ln, "message": "TLS 'insecure: true' disables certificate verification."})
        if re.search(r"\bverify\s*[:=]\s*false\b", line, re.IGNORECASE):
            findings.append({"rule_id": "NATS-TLS-003", "severity": "MEDIUM", "line": ln, "message": "TLS client certificate verification ('verify: false') is disabled."})
        if re.search(r"\ballow_non_tls\s*[:=]\s*true\b", line, re.IGNORECASE):
            findings.append({"rule_id": "NATS-TLS-004", "severity": "HIGH", "line": ln, "message": "allow_non_tls: true permits plaintext downgrade alongside TLS."})

    for ln, line in lines:
        if re.search(r"\bhttp_port\s*[:=]\s*\d+", line) or re.search(r"\bhttp\s*[:=]\s*[\"']?(0\.0\.0\.0)?:?\d+", line):
            findings.append({"rule_id": "NATS-MON-001", "severity": "MEDIUM", "line": ln, "message": "Plaintext HTTP monitoring endpoint (http_port) enabled; prefer https_port bound to localhost."})

    js_match = re.search(r"\bjetstream\s*[:=]?\s*(\{[^}]*\}|enabled|true)", full, re.DOTALL)
    if js_match:
        js_ln = next((ln for ln, l in lines if "jetstream" in l), 1)
        js_body = js_match.group(1)
        if not re.search(r"\b(cipher|key)\s*[:=]", js_body):
            findings.append({"rule_id": "NATS-JS-001", "severity": "MEDIUM", "line": js_ln, "message": "JetStream enabled without at-rest encryption ('cipher' / 'key' or NATS_JETSTREAM_KEY)."})
        if not re.search(r"\bmax_mem(ory_store)?\s*[:=]", js_body) and not re.search(r"\bmax_file(_store)?\s*[:=]", js_body):
            findings.append({"rule_id": "NATS-JS-002", "severity": "LOW", "line": js_ln, "message": "JetStream lacks explicit max_mem/max_file quotas, risking disk/RAM exhaustion."})

    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("nats-server-auditor", audit_nats_conf))
