"""OpenBao Secrets Server HCL/JSON/Compose Hardening Auditor (V2, CVE-2026-104088)."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List, Tuple

TOOL_NAME = "openbao-auditor"
TOOL_VERSION = "1.1.0"
INFO_URI = "https://nvd.nist.gov/vuln/detail/CVE-2026-104088"


def parse_semver_with_pre(tag: str) -> Tuple[int, int, int, int] | None:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)(-[A-Za-z0-9._-]+)?", tag)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), (0 if m.group(4) else 1)


def strip_hcl_comments(text: str) -> List[Tuple[int, str]]:
    """Strip /* ... */, #, and // comments while preserving quoted strings and URLs (://)."""
    out: List[Tuple[int, str]] = []
    in_block = False
    for lineno, raw in enumerate(text.splitlines(), 1):
        buf = []
        i, n = 0, len(raw)
        in_s, in_d = False, False
        while i < n:
            if in_block:
                if raw[i:i + 2] == "*/":
                    in_block = False
                    i += 2
                else:
                    i += 1
                continue
            ch = raw[i]
            if ch == "'" and not in_d:
                in_s = not in_s
                buf.append(ch); i += 1
            elif ch == '"' and not in_s:
                in_d = not in_d
                buf.append(ch); i += 1
            elif not in_s and not in_d:
                if raw[i:i + 2] == "/*":
                    in_block = True
                    i += 2
                elif ch == "#" and (i == 0 or raw[i - 1].isspace()):
                    break
                elif raw[i:i + 2] == "//" and (i == 0 or raw[i - 1] != ":"):
                    break
                else:
                    buf.append(ch); i += 1
            else:
                buf.append(ch); i += 1
        out.append((lineno, "".join(buf).strip()))
    return out


def audit_config(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    for lineno, clean in strip_hcl_comments(text):
        if not clean:
            continue

        # BAO-001: Vulnerable OpenBao version (< 2.6.2, exact image basename or openbao_version)
        m_ver = re.search(r'\bopenbao_version\s*[:=]\s*["\']?([^"\'\s,]+)["\']?', clean, re.I)
        m_img = re.search(r'\bimage\s*[:=]\s*["\']?([^"\'\s,]+)["\']?', clean, re.I)
        target_tag = None
        raw_ref = None
        if m_ver:
            raw_ref = m_ver.group(1)
            target_tag = raw_ref
        elif m_img:
            raw_ref = m_img.group(1)
            repo_part = raw_ref.split("://")[-1]
            last_seg = repo_part.rsplit("/", 1)[-1]
            base_name = last_seg.split(":", 1)[0].lower()
            if base_name == "openbao":
                target_tag = last_seg.split(":", 1)[1] if ":" in last_seg else "latest"

        if target_tag is not None:
            sv = parse_semver_with_pre(target_tag)
            if sv is None or sv < (2, 6, 2, 1):
                findings.append({
                    "rule_id": "BAO-001",
                    "severity": "CRITICAL",
                    "cve": "CVE-2026-104088",
                    "title": "Vulnerable or unpinned OpenBao version (< 2.6.2)",
                    "detail": f"Detected OpenBao '{raw_ref}'; CVE-2026-104088 requires stable >= 2.6.2.",
                    "remediation": "Upgrade OpenBao to stable >= 2.6.2 and pin exact image tag.",
                    "line": lineno,
                })

        # BAO-002: TLS disabled (HCL, HCL-JSON, YAML, single/double quotes)
        if re.search(r'["\']?tls_disable["\']?\s*[:=]\s*["\']?(?:1|true)["\']?', clean, re.I):
            findings.append({
                "rule_id": "BAO-002",
                "severity": "CRITICAL",
                "cve": "CVE-2026-104088",
                "title": "Plaintext HTTP listener (tls_disable enabled)",
                "detail": "OpenBao listener disables TLS, exposing tokens and secrets in transit.",
                "remediation": "Set tls_disable = false and configure TLS certificates.",
                "line": lineno,
            })

        # BAO-003: raw_storage_endpoint
        if re.search(r'["\']?raw_storage_endpoint["\']?\s*[:=]\s*["\']?true["\']?', clean, re.I):
            findings.append({
                "rule_id": "BAO-003",
                "severity": "HIGH",
                "cve": "CVE-2026-104088",
                "title": "raw_storage_endpoint enabled",
                "detail": "raw_storage_endpoint allows direct barrier storage access.",
                "remediation": "Set raw_storage_endpoint = false in production.",
                "line": lineno,
            })

        # BAO-004: disable_mlock
        if re.search(r'["\']?disable_mlock["\']?\s*[:=]\s*["\']?true["\']?', clean, re.I):
            findings.append({
                "rule_id": "BAO-004",
                "severity": "MEDIUM",
                "cve": "CVE-2026-104088",
                "title": "Memory locking disabled (disable_mlock = true)",
                "detail": "Unsealed secrets may be paged out to disk swap.",
                "remediation": "Set disable_mlock = false and grant IPC_LOCK capability.",
                "line": lineno,
            })

        # BAO-005: Dev mode / static root token
        if re.search(r'(?:BAO_DEV_ROOT_TOKEN_ID|\bserver\b.*(?:--?dev\b)|["\']--?dev["\'])', clean):
            findings.append({
                "rule_id": "BAO-005",
                "severity": "CRITICAL",
                "cve": "CVE-2026-104088",
                "title": "OpenBao dev mode or static root token configured",
                "detail": f"Line '{clean[:80]}' runs OpenBao in dev mode or sets a static root token.",
                "remediation": "Remove -dev/--dev and BAO_DEV_ROOT_TOKEN_ID in production.",
                "line": lineno,
            })

    return findings


def build_sarif(tool_name: str, tool_version: str, info_uri: str, findings: list, target: str) -> dict:
    rules = []
    rule_idx = {}
    results = []
    sev_map = {"CRITICAL": ("error", "9.5"), "HIGH": ("error", "7.8"), "MEDIUM": ("warning", "5.3"), "LOW": ("note", "3.1")}
    norm_uri = target if "://" in target else os.path.basename(target)
    for f in findings:
        rid = f["rule_id"]
        level, sec_score = sev_map.get(f["severity"], ("warning", "5.0"))
        if rid not in rule_idx:
            rule_idx[rid] = len(rules)
            rules.append({
                "id": rid,
                "name": rid,
                "shortDescription": {"text": f["title"]},
                "fullDescription": {"text": f["detail"]},
                "defaultConfiguration": {"level": level},
                "help": {"text": f["remediation"]},
                "properties": {"severity": f["severity"], "security-severity": sec_score, "cve": f.get("cve", "")},
            })
        results.append({
            "ruleId": rid,
            "ruleIndex": rule_idx[rid],
            "level": level,
            "message": {"text": f["detail"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": norm_uri},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {
                "driver": {
                    "name": tool_name,
                    "version": tool_version,
                    "informationUri": info_uri,
                    "rules": rules,
                }
            },
            "results": results,
        }],
    }


def run_cli(audit_fn, tool_name: str, tool_version: str, info_uri: str, desc: str, argv=None) -> int:
    ap = argparse.ArgumentParser(description=desc)
    ap.add_argument("target")
    grp = ap.add_mutually_exclusive_group()
    grp.add_argument("--sarif", action="store_true", help="Output SARIF 2.1.0 JSON")
    grp.add_argument("--json", action="store_true", help="Output structured JSON")
    args = ap.parse_args(argv)
    try:
        with open(args.target, encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error reading '{args.target}': {exc}", file=sys.stderr)
        return 1
    try:
        findings = audit_fn(text)
    except ValueError as exc:
        print(f"Error parsing '{args.target}': {exc}", file=sys.stderr)
        return 1
    if args.sarif:
        print(json.dumps(build_sarif(tool_name, tool_version, info_uri, findings, args.target), indent=2))
    elif args.json:
        print(json.dumps({"tool": tool_name, "target": args.target, "findings": findings}, indent=2))
    else:
        for item in findings:
            print(f"[{item['severity']}] {item['rule_id']} (L{item['line']}): {item['title']} - {item['detail']}")
        print(f"Total findings: {len(findings)}")
    return 2 if findings else 0


def main(argv=None) -> int:
    return run_cli(audit_config, TOOL_NAME, TOOL_VERSION, INFO_URI,
                   "Audit OpenBao config for CVE-2026-104088 & hardening.", argv)


if __name__ == "__main__":
    sys.exit(main())
