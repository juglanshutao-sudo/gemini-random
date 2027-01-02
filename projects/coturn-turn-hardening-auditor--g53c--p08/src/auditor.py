"""Offline Static Security Auditor for Coturn turnserver.conf (JSON + SARIF 2.1.0)."""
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
    return "".join(out).strip()


def _is_truthy(val: str) -> bool:
    return val.strip().lower() not in ("0", "false", "no", "off")


def audit_config(text: str, version: str = "") -> List[dict]:
    findings = []
    if version:
        v = _parse_ver(version)
        if v < (4, 19, 0, 1):
            findings.append({
                "rule_id": "COTURN-CVE-2026-146839",
                "severity": "CRITICAL",
                "title": "Coturn < 4.19.0 Admin Telnet CLI Use-After-Free",
                "message": f"Coturn {version} is vulnerable to CVE-2026-146839. Upgrade to >= 4.19.0 and set no-cli.",
                "line": 1,
            })
        if (4, 15, 0, 0) <= v < (4, 16, 0, 1):
            findings.append({
                "rule_id": "COTURN-CVE-2026-68555",
                "severity": "HIGH",
                "title": "Coturn 4.15.x Mobility Allocation Memory Exhaustion",
                "message": f"Coturn {version} is vulnerable to CVE-2026-68555 when mobility is active. Upgrade to >= 4.16.0.",
                "line": 1,
            })
        if v < (4, 10, 0, 1):
            findings.append({
                "rule_id": "COTURN-CVE-2026-43994",
                "severity": "CRITICAL",
                "title": "Coturn < 4.10.0 OAuth GCM Stack Buffer Overflow",
                "message": f"Coturn {version} is vulnerable to CVE-2026-43994. Upgrade to >= 4.10.0.",
                "line": 1,
            })

    no_cli = False
    denied_loopback = False
    denied_linklocal = False
    has_auth = False
    has_cert = False
    has_pkey = False
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = _strip_comment(raw)
        if not line:
            continue
        if "=" in line:
            k_raw, val = line.split("=", 1)
        else:
            k_raw, val = line, "true"
        key = k_raw.strip().lstrip("-").lower()
        val_l = val.strip().strip("'\"").lower()
        truthy = _is_truthy(val_l)

        if key == "no-cli":
            no_cli = truthy
        elif key in ("lt-cred-mech", "use-auth-secret") and truthy:
            has_auth = True
        elif key == "cert" and val_l:
            has_cert = True
        elif key == "pkey" and val_l:
            has_pkey = True
        elif key == "denied-peer-ip":
            if val_l in ("127.0.0.0-127.255.255.255", "127.0.0.0/8"):
                denied_loopback = True
            if val_l in ("169.254.0.0-169.254.255.255", "169.254.0.0/16"):
                denied_linklocal = True
        elif key == "no-auth" and truthy:
            findings.append({
                "rule_id": "COTURN-NO-AUTH",
                "severity": "CRITICAL",
                "title": "Anonymous TURN relay enabled (no-auth)",
                "message": "Remove no-auth and enforce lt-cred-mech or use-auth-secret.",
                "line": lineno,
            })
        elif key == "mobility" and truthy:
            findings.append({
                "rule_id": "COTURN-MOBILITY-ENABLED",
                "severity": "MEDIUM",
                "title": "RFC 8016 mobility handoff enabled (CVE-2026-68555 surface)",
                "message": "Disable mobility unless explicitly required and enforce user-quota.",
                "line": lineno,
            })
        elif key in ("no-tls", "no-dtls") and truthy:
            findings.append({
                "rule_id": "COTURN-TLS-DISABLED",
                "severity": "HIGH",
                "title": "Encrypted TURN transport disabled (no-tls / no-dtls)",
                "message": f"Remove {key} and configure valid cert and pkey.",
                "line": lineno,
            })
        elif key == "allow-loopback-peers" and truthy:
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
    if not (denied_loopback and denied_linklocal):
        findings.append({
            "rule_id": "COTURN-NO-DENIED-PEER-IP",
            "severity": "HIGH",
            "title": "Incomplete denied-peer-ip for loopback/link-local SSRF protection",
            "message": "Deny full 127.0.0.0-127.255.255.255 and 169.254.0.0-169.254.255.255 ranges.",
            "line": 1,
        })
    if not (has_cert and has_pkey):
        findings.append({
            "rule_id": "COTURN-MISSING-TLS-CERT",
            "severity": "MEDIUM",
            "title": "TLS cert/pkey pair not configured",
            "message": "Configure both cert= and pkey= for encrypted TURN/TURNS transport.",
            "line": 1,
        })
    return findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Coturn TURN/STUN Hardening Auditor")
    ap.add_argument("config", help="Path to turnserver.conf")
    ap.add_argument("--version", default="")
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
