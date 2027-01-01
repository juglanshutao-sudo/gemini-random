"""Offline FreeRADIUS EAP & clients.conf Hardening Auditor (CVE-2026-127029 / CVE-2026-127030)."""

import argparse
import json
import re
import sys
from pathlib import Path


def parse_version(raw: str):
    """Parse semver with prerelease flag: (major, minor, patch, is_prerelease)."""
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?(?:[-_]([A-Za-z0-9.]+))?", raw.strip())
    if not m:
        return None
    maj, mn = int(m.group(1)), int(m.group(2))
    pat = int(m.group(3)) if m.group(3) is not None else 0
    is_pre = bool(m.group(4))
    return (maj, mn, pat, is_pre)


def ver_lt(v, target: tuple[int, int, int]) -> bool:
    """True if v < target; prerelease on exact target (e.g., 3.5.4-rc1) counts as < 3.5.4."""
    maj, mn, pat, is_pre = v
    core = (maj, mn, pat)
    if core < target:
        return True
    if core == target and is_pre:
        return True
    return False


def strip_inline_comment(line: str, markers: str = "#;") -> str:
    in_sq = False
    in_dq = False
    out = []
    for ch in line:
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
    s = unquote(val).lower().strip()
    return bool(re.search(r"(^|[\s,:])(0\.0\.0\.0|\*|\[::\]|\[::0\]|:::|::0?($|[:/\s]))", s))


def to_sarif(tool_name: str, filepath: str, findings: list[dict]) -> dict:
    lvl_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0"}},
            "results": [
                {
                    "ruleId": f["rule_id"],
                    "level": lvl_map.get(f["severity"], "warning"),
                    "message": {"text": f"{f['title']}: {f['detail']}"},
                    "locations": [{
                        "physicalLocation": {
                            "artifactLocation": {"uri": filepath},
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
    active_lines: list[tuple[int, str]] = []

    for lineno, raw in enumerate(text.splitlines(), 1):
        if not ver_str:
            m = re.search(r"freeradius[_\s-]*version\s*[:=]\s*([0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.]+)?)", raw, re.I)
            if m:
                ver_str = m.group(1)
        cleaned = strip_inline_comment(raw, "#")
        if cleaned:
            active_lines.append((lineno, cleaned))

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

    for lineno, line in active_lines:
        low = line.lower()
        if re.match(r"^sim\s*\{", low) or re.search(r"default_eap_type\s*=\s*sim\b", low):
            findings.append({
                "rule_id": "FREERADIUS-CVE-2026-127029-EAP-SIM",
                "severity": "CRITICAL",
                "line": lineno,
                "title": "EAP-SIM module enabled (CVE-2026-127029 stack buffer overflow DoS)",
                "detail": "Disable EAP-SIM submodule or upgrade to patched FreeRADIUS.",
            })
        if re.match(r"^fast\s*\{", low) or re.search(r"default_eap_type\s*=\s*fast\b", low):
            findings.append({
                "rule_id": "FREERADIUS-CVE-2026-127030-EAP-FAST",
                "severity": "CRITICAL",
                "line": lineno,
                "title": "EAP-FAST module enabled (CVE-2026-127030 session ticket stack overflow)",
                "detail": "Comment out the `fast { ... }` block and do not set default_eap_type = fast.",
            })
        m_ip = re.match(r"ipaddr\s*=\s*(.+)$", line, re.I)
        if m_ip:
            ip = unquote(m_ip.group(1))
            if ip in ("0.0.0.0/0", "::/0", "*"):
                findings.append({
                    "rule_id": "FREERADIUS-OPEN-CLIENT-SUBNET",
                    "severity": "HIGH",
                    "line": lineno,
                    "title": "Wildcard RADIUS client subnet",
                    "detail": f"ipaddr='{ip}' allows untrusted NAS sources on UDP/1812.",
                })
        m_sec = re.match(r"secret\s*=\s*(.+)$", line, re.I)
        if m_sec:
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
