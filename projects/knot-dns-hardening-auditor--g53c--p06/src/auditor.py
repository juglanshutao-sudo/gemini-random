"""Offline Static Security Auditor for Knot DNS knot.conf (JSON + SARIF 2.1.0)."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import List, Tuple

def to_sarif(tool_name: str, file_path: str, findings: list) -> dict:
    rules = []
    seen = set()
    results = []
    for f in findings:
        rid = f["rule_id"]
        if rid not in seen:
            seen.add(rid)
            rules.append({
                "id": rid,
                "name": rid,
                "shortDescription": {"text": f["title"]},
                "defaultConfiguration": {"level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning"},
            })
        results.append({
            "ruleId": rid,
            "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": str(file_path)},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0", "rules": rules}},
            "results": results,
        }],
    }


def _parse_ver(v: str) -> Tuple[int, int, int]:
    m = re.match(r"^\s*(\d+)\.(\d+)(?:\.(\d+))?", v)
    if not m:
        raise ValueError(f"Invalid version: {v}")
    return int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)


def _strip_comment(line: str) -> str:
    in_q = None
    out = []
    for ch in line:
        if in_q:
            out.append(ch)
            if ch == in_q:
                in_q = None
        else:
            if ch in ("'", '"'):
                in_q = ch
                out.append(ch)
            elif ch == "#":
                break
            else:
                out.append(ch)
    return "".join(out).strip()


def audit_config(text: str, version: str = "") -> List[dict]:
    findings = []
    if version:
        v = _parse_ver(version)
        if v < (3, 5, 10) or ((3, 6, 0) <= v < (3, 6, 2)):
            findings.append({
                "rule_id": "KNOT-CVE-2026-156850",
                "severity": "HIGH",
                "title": "Knot DNS compression-pointer CPU DoS (CVE-2026-156850)",
                "message": f"Knot DNS {version} is vulnerable to CVE-2026-156850 in knot_dname_wire_check(). Upgrade to >= 3.5.10 or >= 3.6.2.",
                "line": 1,
            })

    has_rrl = False
    has_user = False
    has_version_hide = False
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = _strip_comment(raw)
        if not line:
            continue
        low = line.lower()
        if re.search(r"mod-rrl", low):
            has_rrl = True
        if re.match(r"^user\s*:", low):
            has_user = True
            if re.search(r"^user\s*:\s*['\"]?root\b", low):
                findings.append({
                    "rule_id": "KNOT-RUN-AS-ROOT",
                    "severity": "HIGH",
                    "title": "Knot DNS configured to run as root",
                    "message": "Run knotd under a dedicated unprivileged user (e.g., knot:knot).",
                    "line": lineno,
                })
        if re.match(r"^version\s*:\s*['\"]?(off|none|\"\")", low) or re.match(r'^version\s*:\s*""$', low):
            has_version_hide = True
        if re.search(r"\baddress\s*:\s*\[?\s*['\"]?(0\.0\.0\.0/0|::/0)['\"]?", low):
            findings.append({
                "rule_id": "KNOT-OPEN-ACL",
                "severity": "CRITICAL",
                "title": "Unrestricted ACL address (0.0.0.0/0 or ::/0)",
                "message": "Restrict zone transfer / notify / update ACLs to explicit peer IPs and TSIG keys.",
                "line": lineno,
            })
        if re.match(r"^dnssec-signing\s*:\s*(off|false|no)\b", low):
            findings.append({
                "rule_id": "KNOT-DNSSEC-OFF",
                "severity": "MEDIUM",
                "title": "DNSSEC signing explicitly disabled",
                "message": "Enable dnssec-signing: on for authoritative zones.",
                "line": lineno,
            })

    if not has_rrl:
        findings.append({
            "rule_id": "KNOT-NO-RRL",
            "severity": "HIGH",
            "title": "Response Rate Limiting (mod-rrl) not configured",
            "message": "Enable mod-rrl to mitigate DNS amplification and UDP query floods.",
            "line": 1,
        })
    if not has_user:
        findings.append({
            "rule_id": "KNOT-NO-USER-DROP",
            "severity": "MEDIUM",
            "title": "No unprivileged server.user directive configured",
            "message": "Configure server.user: knot:knot to drop privileges after binding port 53.",
            "line": 1,
        })
    if not has_version_hide:
        findings.append({
            "rule_id": "KNOT-VERSION-DISCLOSURE",
            "severity": "LOW",
            "title": "CHAOS version.bind disclosure not disabled",
            "message": "Set version: off in server: section to prevent software fingerprinting.",
            "line": 1,
        })
    return findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Knot DNS Hardening Auditor")
    ap.add_argument("config", help="Path to knot.conf")
    ap.add_argument("--version", default="", help="Deployed Knot DNS version (e.g. 3.6.1)")
    ap.add_argument("--format", choices=("json", "sarif"), default="json")
    args = ap.parse_args(argv)
    text = Path(args.config).read_text(encoding="utf-8")
    findings = audit_config(text, args.version)
    if args.format == "sarif":
        print(json.dumps(to_sarif("knot-dns-hardening-auditor", args.config, findings), indent=2))
    else:
        print(json.dumps({"tool": "knot-dns-hardening-auditor", "findings": findings}, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
