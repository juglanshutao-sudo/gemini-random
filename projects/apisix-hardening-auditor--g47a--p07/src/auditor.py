"""Apache APISIX Gateway & Ingress Hardening Auditor (V2, CVE-2026-156463 / CVE-2026-124719)."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List, Tuple

TOOL_NAME = "apisix-auditor"
TOOL_VERSION = "1.1.0"
INFO_URI = "https://www.cve.org/CVERecord?id=CVE-2026-156463"

DEFAULT_ADMIN_KEYS = {
    "edd1c9f034335f136f87ad84b625c8f1",
    "4054f7cf07e344346cd3f287985e76a2",
}


def parse_semver_with_pre(tag: str) -> Tuple[int, int, int, int] | None:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)(-[A-Za-z0-9._-]+)?", tag)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), (0 if m.group(4) else 1)


def strip_unquoted_comment(line: str) -> str:
    in_s, in_d = False, False
    for idx, ch in enumerate(line):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d:
            if idx == 0 or line[idx - 1].isspace():
                return line[:idx].rstrip()
    return line.rstrip()


def audit_config(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    in_admin_key = False
    admin_key_indent = -1
    in_allow_admin = False
    allow_admin_indent = -1

    for lineno, raw in enumerate(text.splitlines(), 1):
        clean_full = strip_unquoted_comment(raw)
        clean = clean_full.strip()
        if not clean:
            continue
        indent = len(clean_full) - len(clean_full.lstrip(" "))

        if re.match(r"^admin_key:\s*$", clean):
            in_admin_key, admin_key_indent = True, indent
        elif in_admin_key and indent <= admin_key_indent and not clean.startswith("-"):
            in_admin_key = False

        if re.match(r"^allow_admin:\s*", clean):
            in_allow_admin, allow_admin_indent = True, indent
        elif in_allow_admin and indent <= allow_admin_indent and not clean.startswith("-"):
            in_allow_admin = False

        # APX-001 / APX-002: Image versions
        m_img = re.search(r"(?:image|ingress_image):\s*['\"]?([^'\"\s]+)['\"]?", clean)
        if m_img:
            img = m_img.group(1)
            low = img.lower()
            last_seg = low.rsplit("/", 1)[-1]
            repo_base = last_seg.split(":", 1)[0]
            tag = last_seg.split(":", 1)[1] if ":" in last_seg else "latest"
            sv = parse_semver_with_pre(tag)
            if "apisix-ingress-controller" in low:
                if sv is None or sv <= (2, 2, 0, 1):
                    findings.append({
                        "rule_id": "APX-001",
                        "severity": "CRITICAL",
                        "cve": "CVE-2026-156463",
                        "title": "Vulnerable APISIX Ingress Controller (<= 2.2.0)",
                        "detail": f"Image '{img}' allows secret/Admin API key disclosure via Ingress/Gateway API.",
                        "remediation": "Upgrade apisix-ingress-controller to >= 2.2.1 and restrict RBAC.",
                        "line": lineno,
                    })
            elif repo_base == "apisix":
                if sv is None or sv < (3, 20, 0, 1):
                    findings.append({
                        "rule_id": "APX-002",
                        "severity": "HIGH",
                        "cve": "CVE-2026-124719",
                        "title": "Outdated Apache APISIX gateway image (< 3.20.0)",
                        "detail": f"Image '{img}' is older than stable 3.20.0 (CVE-2026-124719).",
                        "remediation": "Upgrade APISIX gateway image to stable >= 3.20.0.",
                        "line": lineno,
                    })

        # APX-003: Exact upstream default key anywhere, OR weak key scoped to admin_key block
        if any(dk in clean.lower() for dk in DEFAULT_ADMIN_KEYS):
            findings.append({
                "rule_id": "APX-003",
                "severity": "CRITICAL",
                "cve": "CVE-2026-156463",
                "title": "Default APISIX Admin API key detected",
                "detail": "Upstream default APISIX admin key found in configuration.",
                "remediation": "Rotate admin_key to a >= 32-char random secret.",
                "line": lineno,
            })
        elif in_admin_key:
            m_key = re.search(r"\bkey:\s*['\"]?([^'\"\s]+)['\"]?", clean)
            if m_key and len(m_key.group(1)) < 24:
                findings.append({
                    "rule_id": "APX-003",
                    "severity": "CRITICAL",
                    "cve": "CVE-2026-156463",
                    "title": "Weak APISIX Admin API key (< 24 chars)",
                    "detail": f"Admin key (len={len(m_key.group(1))}) is shorter than 24 characters.",
                    "remediation": "Rotate admin_key to a >= 32-char random secret.",
                    "line": lineno,
                })

        # APX-004: allow_admin: 0.0.0.0/0 (scoped to allow_admin block)
        if in_allow_admin and re.search(r"0\.0\.0\.0/0|::/0", clean):
            findings.append({
                "rule_id": "APX-004",
                "severity": "HIGH",
                "cve": "CVE-2026-156463",
                "title": "Admin API allowlist open to 0.0.0.0/0 or ::/0",
                "detail": "allow_admin permits connections from any IP address.",
                "remediation": "Restrict allow_admin to 127.0.0.0/24 or internal management CIDR.",
                "line": lineno,
            })

        # APX-005: Plaintext etcd endpoint (with or without explicit port)
        if re.search(r"http://[^\s'\"]*(?:etcd|:2379|:2380)", clean, re.I):
            findings.append({
                "rule_id": "APX-005",
                "severity": "MEDIUM",
                "cve": "CVE-2026-156463",
                "title": "Plaintext HTTP etcd endpoint configured",
                "detail": f"etcd host '{clean[:70]}' lacks TLS encryption.",
                "remediation": "Use https:// etcd endpoints with client certificate mTLS.",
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
                   "Audit Apache APISIX config for CVE-2026-156463 & hardening.", argv)


if __name__ == "__main__":
    sys.exit(main())
