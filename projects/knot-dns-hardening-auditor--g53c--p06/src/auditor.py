"""Offline Static Security Auditor for Knot DNS knot.conf (JSON + SARIF 2.1.0)."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import List, Tuple

def _sarif_level(sev: str) -> str:
    if sev in ("CRITICAL", "HIGH"):
        return "error"
    if sev == "MEDIUM":
        return "warning"
    return "note"


def to_sarif(tool_name: str, file_path: str, findings: list) -> dict:
    rules = []
    rule_idx = {}
    results = []
    for f in findings:
        rid = f["rule_id"]
        if rid not in rule_idx:
            rule_idx[rid] = len(rules)
            rules.append({
                "id": rid,
                "name": rid,
                "shortDescription": {"text": f["title"]},
                "defaultConfiguration": {"level": _sarif_level(f["severity"])},
            })
        results.append({
            "ruleId": rid,
            "ruleIndex": rule_idx[rid],
            "level": _sarif_level(f["severity"]),
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": str(file_path).replace("\\", "/")},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.1.0", "rules": rules}},
            "results": results,
        }],
    }


def _parse_ver(v: str) -> Tuple[int, int, int, int]:
    m = re.fullmatch(r"\s*(\d+)\.(\d+)(?:\.(\d+))?(?:-(?:rc|pre|alpha|beta)\d*)?\s*", v, re.I)
    if not m:
        raise ValueError(f"Invalid version: {v}")
    return int(m.group(1)), int(m.group(2)), int(m.group(3) or 0), (0 if "-" in v else 1)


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
    return "".join(out)


def audit_config(text: str, version: str = "") -> List[dict]:
    findings = []
    if version:
        v = _parse_ver(version)
        if v < (3, 5, 10, 1) or ((3, 6, 0, 0) <= v < (3, 6, 2, 1)):
            findings.append({
                "rule_id": "KNOT-CVE-2026-156850",
                "severity": "HIGH",
                "title": "Knot DNS compression-pointer CPU DoS (CVE-2026-156850)",
                "message": f"Knot DNS {version} is vulnerable to CVE-2026-156850. Upgrade to >= 3.5.10 or >= 3.6.2.",
                "line": 1,
            })

    section = ""
    in_acl_address = False
    rrl_attached = False
    has_user = False
    has_version_hide = False
    for lineno, raw in enumerate(text.splitlines(), 1):
        stripped_raw = _strip_comment(raw).rstrip()
        if not stripped_raw.strip():
            continue
        indent = len(stripped_raw) - len(stripped_raw.lstrip(" "))
        line = stripped_raw.strip()
        low = line.lower()
        if indent == 0 and line.endswith(":"):
            section = low[:-1].strip()
            in_acl_address = False
            continue

        if section in ("template", "zone"):
            if re.search(r"^(global-module|module)\s*:.*mod-rrl", low):
                rrl_attached = True
            if re.match(r"^dnssec-signing\s*:\s*(off|false|no)\s*$", low):
                findings.append({
                    "rule_id": "KNOT-DNSSEC-OFF",
                    "severity": "MEDIUM",
                    "title": "DNSSEC signing explicitly disabled",
                    "message": "Enable dnssec-signing: on for authoritative zones.",
                    "line": lineno,
                })
        elif section == "server":
            if re.match(r"^user\s*:", low):
                has_user = True
                val = low.split(":", 1)[1].strip().strip("'\"")
                parts = [p.strip() for p in val.split(":")]
                if any(p == "root" for p in parts):
                    findings.append({
                        "rule_id": "KNOT-RUN-AS-ROOT",
                        "severity": "HIGH",
                        "title": "Knot DNS configured with root user or group",
                        "message": "Run knotd under a dedicated unprivileged user:group (e.g., knot:knot).",
                        "line": lineno,
                    })
            if re.match(r"""^version\s*:\s*(?:""|''|['"]?(?:off|none)['"]?)\s*$""", low):
                has_version_hide = True
        elif section == "acl":
            if re.match(r"^-?\s*address\s*:", low):
                val = low.split(":", 1)[1].strip()
                in_acl_address = (val == "")
                if re.search(r"(?<![0-9a-f:])(0\.0\.0\.0/0|::0?/0)(?![0-9a-f])", val):
                    findings.append({
                        "rule_id": "KNOT-OPEN-ACL",
                        "severity": "CRITICAL",
                        "title": "Unrestricted ACL address (0.0.0.0/0 or ::/0)",
                        "message": "Restrict zone transfer / notify / update ACLs to explicit peer IPs and TSIG keys.",
                        "line": lineno,
                    })
            elif in_acl_address and low.startswith("-"):
                if re.search(r"(?<![0-9a-f:])(0\.0\.0\.0/0|::0?/0)(?![0-9a-f])", low):
                    findings.append({
                        "rule_id": "KNOT-OPEN-ACL",
                        "severity": "CRITICAL",
                        "title": "Unrestricted ACL address in YAML list (0.0.0.0/0 or ::/0)",
                        "message": "Restrict zone transfer / notify / update ACLs to explicit peer IPs and TSIG keys.",
                        "line": lineno,
                    })
            elif not low.startswith("-"):
                in_acl_address = False

    if not rrl_attached:
        findings.append({
            "rule_id": "KNOT-NO-RRL",
            "severity": "HIGH",
            "title": "Response Rate Limiting (mod-rrl) not attached to template/zone",
            "message": "Enable mod-rrl and attach via global-module: mod-rrl/... in template/zone.",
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
    ap.add_argument("--version", default="")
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
