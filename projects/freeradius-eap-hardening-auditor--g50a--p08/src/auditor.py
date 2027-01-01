"""Offline FreeRADIUS EAP & clients.conf Hardening Auditor V2 (CVE-2026-127029 / CVE-2026-127030)."""

import argparse
import json
import re
import sys
from pathlib import Path


import ipaddress
import urllib.parse


def parse_version(raw: str):
    """Parse semver distinguishing true prereleases (rc/alpha/beta/pre/dev/M1) from distro patch suffixes (-1, -1ubuntu1)."""
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?(?:([-_~]?)([A-Za-z0-9.]+))?", raw.strip())
    if not m:
        return None
    maj, mn = int(m.group(1)), int(m.group(2))
    pat = int(m.group(3)) if m.group(3) is not None else 0
    sep, suffix = m.group(4) or "", (m.group(5) or "").lower()
    is_pre = False
    if suffix:
        if sep == "~" or re.match(r"^(rc|alpha|beta|pre|dev|m\d+|snapshot)", suffix):
            is_pre = True
    return (maj, mn, pat, is_pre)


def ver_lt(v, target: tuple[int, int, int]) -> bool:
    maj, mn, pat, is_pre = v
    core = (maj, mn, pat)
    return core < target or (core == target and is_pre)


def strip_inline_comment(line: str, markers: str = "#;") -> str:
    in_sq = False
    in_dq = False
    esc = False
    out = []
    for ch in line:
        if esc:
            out.append(ch)
            esc = False
            continue
        if ch == "\\" and (in_sq or in_dq):
            out.append(ch)
            esc = True
            continue
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
        elif ch in markers and not in_sq and not in_dq:
            break
        out.append(ch)
    return "".join(out).strip()


def unquote(val: str) -> str:
    s = val.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        return s[1:-1].strip()
    return s


def is_wildcard_bind(val: str) -> bool:
    s = unquote(val).strip().lower()
    if not s:
        return False
    for tok in re.split(r"[\s,]+", s):
        if tok in ("*", "0.0.0.0", "::", "[::]", ":::"):
            return True
        host = tok
        if host.startswith("[") and "]" in host:
            host = host[1:host.index("]")]
        elif host.count(":") == 1 and not host.startswith(":"):
            host = host.split(":", 1)[0]
        if "/" in host:
            try:
                net = ipaddress.ip_network(host, strict=False)
                if net.prefixlen == 0:
                    return True
            except ValueError:
                pass
            continue
        try:
            if ipaddress.ip_address(host).is_unspecified:
                return True
        except ValueError:
            pass
    return False


def to_sarif(tool_name: str, filepath: str, findings: list[dict]) -> dict:
    lvl_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    sev_score = {"CRITICAL": "9.5", "HIGH": "8.0", "MEDIUM": "5.5", "LOW": "3.0"}
    rules_seen = {}
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules_seen:
            rules_seen[rid] = {
                "id": rid,
                "shortDescription": {"text": f["title"]},
                "properties": {"security-severity": sev_score.get(f["severity"], "5.0")},
            }
    uri = urllib.parse.quote(filepath.replace("\\", "/"), safe="/:")
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(rules_seen.values())}},
            "results": [
                {
                    "ruleId": f["rule_id"],
                    "level": lvl_map.get(f["severity"], "warning"),
                    "message": {"text": f"{f['title']}: {f['detail']}"},
                    "locations": [{
                        "physicalLocation": {
                            "artifactLocation": {"uri": uri},
                            "region": {"startLine": max(1, int(f.get("line", 1)))}
                        }
                    }],
                }
                for f in findings
            ],
        }],
    }



def audit_freeradius(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    cleaned_lines: list[tuple[int, str]] = []

    for lineno, raw in enumerate(text.splitlines(), 1):
        if not version_override:
            m = re.match(r"^\s*#\s*freeradius[_-]?version\s*[:=]\s*([0-9]+\.[0-9]+(?:\.[0-9]+)?(?:[-_~]?[A-Za-z0-9.]+)?)", raw, re.I)
            if m:
                ver_str = m.group(1)
        cleaned = strip_inline_comment(raw, "#")
        if cleaned:
            cleaned_lines.append((lineno, cleaned))

    if ver_str:
        v = parse_version(ver_str)
        if v and ver_lt(v, (3, 2, 8)):
            findings.append({
                "rule_id": "FREERADIUS-VERSION-OLD",
                "severity": "HIGH",
                "line": 1,
                "title": "Unpatched FreeRADIUS release (CVE-2026-127029 / CVE-2026-127030 risk)",
                "detail": f"Detected FreeRADIUS {ver_str} (< 3.2.8); apply Red Hat / upstream security update.",
            })

    # Join for multiline block detection (sim block and fast block)
    joined = "\n".join(line for _, line in cleaned_lines)
    if re.search(r"\bsim\s*\{", joined, re.I) or re.search(r"\bdefault_eap_type\s*=\s*[\"']?sim[\"']?\b", joined, re.I):
        findings.append({
            "rule_id": "FREERADIUS-CVE-2026-127029-EAP-SIM",
            "severity": "CRITICAL",
            "line": 1,
            "title": "EAP-SIM module enabled (CVE-2026-127029 stack buffer overflow DoS)",
            "detail": "Disable EAP-SIM submodule or upgrade to patched FreeRADIUS.",
        })
    if re.search(r"\bfast\s*\{", joined, re.I) or re.search(r"\bdefault_eap_type\s*=\s*[\"']?fast[\"']?\b", joined, re.I):
        findings.append({
            "rule_id": "FREERADIUS-CVE-2026-127030-EAP-FAST",
            "severity": "CRITICAL",
            "line": 1,
            "title": "EAP-FAST module enabled (CVE-2026-127030 session ticket stack overflow)",
            "detail": "Comment out the `fast { ... }` block and do not set default_eap_type = fast.",
        })

    for lineno, line in cleaned_lines:
        for m_ip in re.finditer(r"\bipaddr\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s}]+)", line, re.I):
            ip = unquote(m_ip.group(1))
            if is_wildcard_bind(ip):
                findings.append({
                    "rule_id": "FREERADIUS-OPEN-CLIENT-SUBNET",
                    "severity": "HIGH",
                    "line": lineno,
                    "title": "Wildcard RADIUS client subnet",
                    "detail": f"ipaddr='{ip}' allows untrusted NAS sources on UDP/1812.",
                })
        for m_sec in re.finditer(r"\bsecret\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s}]+)", line, re.I):
            sec = unquote(m_sec.group(1)).strip()
            if sec.lower() in ("testing123", "secret", "password") or len(sec) < 16:
                findings.append({
                    "rule_id": "FREERADIUS-WEAK-SHARED-SECRET",
                    "severity": "HIGH",
                    "line": lineno,
                    "title": "Weak or default RADIUS shared secret",
                    "detail": f"Shared secret length {len(sec)} (<16 or default 'testing123').",
                })
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="FreeRADIUS EAP & clients.conf Hardening Auditor")
    ap.add_argument("config", help="Path to FreeRADIUS config")
    ap.add_argument("--version", default=None)
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    args = ap.parse_args()
    text = Path(args.config).read_text(encoding="utf-8")
    findings = audit_freeradius(text, args.version)
    out = to_sarif("freeradius-eap-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings, "count": len(findings)}
    print(json.dumps(out, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
