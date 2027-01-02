"""Offline Static Security Auditor for Coturn turnserver.conf (JSON + SARIF 2.1.0)."""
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
        if v < (4, 19, 0):
            findings.append({
                "rule_id": "COTURN-CVE-2026-146839",
                "severity": "CRITICAL",
                "title": "Coturn < 4.19.0 Admin Telnet CLI Use-After-Free",
                "message": f"Coturn {version} is vulnerable to CVE-2026-146839 in turn_admin_server. Upgrade to >= 4.19.0 and set no-cli.",
                "line": 1,
            })
        if v == (4, 15, 0):
            findings.append({
                "rule_id": "COTURN-CVE-2026-68555",
                "severity": "HIGH",
                "title": "Coturn 4.15.0 Mobility Allocation Memory Exhaustion",
                "message": "Coturn 4.15.0 is vulnerable to CVE-2026-68555 when --mobility is active. Upgrade to >= 4.16.0.",
                "line": 1,
            })
        if v < (4, 10, 0):
            findings.append({
                "rule_id": "COTURN-CVE-2026-43994",
                "severity": "CRITICAL",
                "title": "Coturn < 4.10.0 OAuth GCM Stack Buffer Overflow",
                "message": f"Coturn {version} is vulnerable to CVE-2026-43994 in decode_oauth_token_gcm(). Upgrade to >= 4.10.0.",
                "line": 1,
            })

    no_cli = False
    has_denied_loopback = False
    has_auth = False
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = _strip_comment(raw)
        if not line:
            continue
        low = line.lower()
        key = low.split("=", 1)[0].strip()
        if key == "no-cli":
            no_cli = True
        elif key in ("lt-cred-mech", "use-auth-secret"):
            has_auth = True
        elif key == "denied-peer-ip" and ("127.0.0.0" in low or "0.0.0.0" in low or "169.254." in low):
            has_denied_loopback = True
        elif key == "no-auth":
            findings.append({
                "rule_id": "COTURN-NO-AUTH",
                "severity": "CRITICAL",
                "title": "Anonymous TURN relay enabled (no-auth)",
                "message": "Remove no-auth and enforce lt-cred-mech or use-auth-secret.",
                "line": lineno,
            })
        elif key == "mobility":
            findings.append({
                "rule_id": "COTURN-MOBILITY-ENABLED",
                "severity": "MEDIUM",
                "title": "RFC 8016 mobility handoff enabled (CVE-2026-68555 surface)",
                "message": "Disable mobility unless explicitly required and enforce user-quota.",
                "line": lineno,
            })
        elif key in ("no-tls", "no-dtls"):
            findings.append({
                "rule_id": "COTURN-TLS-DISABLED",
                "severity": "HIGH",
                "title": f"Encrypted TURN transport disabled ({key})",
                "message": "Enable TLS/DTLS with valid cert and pkey.",
                "line": lineno,
            })
        elif key == "allow-loopback-peers":
            findings.append({
                "rule_id": "COTURN-LOOPBACK-RELAY",
                "severity": "CRITICAL",
                "title": "allow-loopback-peers enables SSRF to localhost services",
                "message": "Remove allow-loopback-peers and deny RFC1918/loopback peer ranges.",
                "line": lineno,
            })

    if not no_cli:
        findings.append({
            "rule_id": "COTURN-CLI-EXPOSED",
            "severity": "HIGH",
            "title": "Admin Telnet CLI not disabled (no-cli missing)",
            "message": "Add no-cli to mitigate CVE-2026-146839 telnet CLI UAF.",
            "line": 1,
        })
    if not has_auth:
        findings.append({
            "rule_id": "COTURN-AUTH-MISSING",
            "severity": "HIGH",
            "title": "No TURN authentication mechanism configured",
            "message": "Enable lt-cred-mech or use-auth-secret.",
            "line": 1,
        })
    if not has_denied_loopback:
        findings.append({
            "rule_id": "COTURN-NO-DENIED-PEER-IP",
            "severity": "HIGH",
            "title": "Missing denied-peer-ip for loopback/link-local SSRF protection",
            "message": "Add denied-peer-ip=127.0.0.0-127.255.255.255 and 169.254.0.0-169.254.255.255.",
            "line": 1,
        })
    return findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Coturn TURN/STUN Hardening Auditor")
    ap.add_argument("config", help="Path to turnserver.conf")
    ap.add_argument("--version", default="", help="Deployed Coturn version (e.g. 4.15.0)")
    ap.add_argument("--format", choices=("json", "sarif"), default="json")
    args = ap.parse_args(argv)
    text = Path(args.config).read_text(encoding="utf-8")
    findings = audit_config(text, args.version)
    if args.format == "sarif":
        print(json.dumps(to_sarif("coturn-turn-hardening-auditor", args.config, findings), indent=2))
    else:
        print(json.dumps({"tool": "coturn-turn-hardening-auditor", "findings": findings}, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
