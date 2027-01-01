"""Offline PowerDNS Authoritative Server pdns.conf Hardening Auditor (SA-2026-14 / CVE-2026-123757..124727)."""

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



def is_pdns_vulnerable(v) -> bool:
    maj, mn, pat, is_pre = v
    if (maj, mn) == (4, 9):
        return ver_lt(v, (4, 9, 19))
    if (maj, mn) == (5, 0):
        return ver_lt(v, (5, 0, 9))
    if (maj, mn) == (5, 1):
        return ver_lt(v, (5, 1, 6))
    return (maj, mn) < (4, 9)


def audit_pdns(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    kv: dict[str, tuple[str, int]] = {}
    ver_str = version_override

    for lineno, raw in enumerate(text.splitlines(), 1):
        if not ver_str:
            m = re.search(r"pdns[_\s-]*version\s*[:=]\s*([0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.]+)?)", raw, re.I)
            if m:
                ver_str = m.group(1)
        cleaned = strip_inline_comment(raw, "#")
        if "=" not in cleaned:
            continue
        k, v = cleaned.split("=", 1)
        kv[k.strip().lower()] = (unquote(v), lineno)

    if "pdns-version" in kv and not version_override:
        ver_str = kv["pdns-version"][0]

    vuln_ver = False
    if ver_str:
        pv = parse_version(ver_str)
        if pv and is_pdns_vulnerable(pv):
            vuln_ver = True
            findings.append({
                "rule_id": "PDNS-SA-2026-14-VERSION",
                "severity": "HIGH",
                "line": 1,
                "title": "Vulnerable PowerDNS Authoritative release (CVE-2026-123757 / CVE-2026-123764)",
                "detail": f"Detected PowerDNS {ver_str}; upgrade to >= 4.9.19, 5.0.9, or 5.1.6.",
            })

    launch = kv.get("launch", ("", 1))[0].lower()
    autosec = kv.get("autosecondary", ("no", 1))[0].lower()
    if "bind" in launch and autosec in ("yes", "true", "1"):
        findings.append({
            "rule_id": "PDNS-CVE-2026-123757-BIND-AUTOSEC",
            "severity": "HIGH" if vuln_ver else "MEDIUM",
            "line": kv.get("autosecondary", ("", 1))[1],
            "title": "Bind backend with autosecondary enabled (CVE-2026-123757 / CVE-2026-123764 risk)",
            "detail": "Disable autosecondary or restrict bind-autoprimaries and upgrade to patched PowerDNS.",
        })

    webserver = kv.get("webserver", ("no", 1))[0].lower()
    ws_addr = kv.get("webserver-address", ("127.0.0.1", 1))[0]
    ws_allow = kv.get("webserver-allow-from", ("127.0.0.1,::1", 1))[0]
    if webserver in ("yes", "true", "1") and (is_wildcard_bind(ws_addr) or "0.0.0.0/0" in ws_allow or "::/0" in ws_allow):
        findings.append({
            "rule_id": "PDNS-CVE-2026-123758-WEBSERVER",
            "severity": "HIGH",
            "line": kv.get("webserver", ("", 1))[1],
            "title": "Internal webserver exposed broadly (CVE-2026-123758 HTTP DoS)",
            "detail": f"webserver-address='{ws_addr}' webserver-allow-from='{ws_allow}'; restrict to loopback/trusted ACL.",
        })

    api = kv.get("api", ("no", 1))[0].lower()
    api_key = kv.get("api-key", ("", 1))[0].strip()
    if api in ("yes", "true", "1") and len(api_key) < 16:
        findings.append({
            "rule_id": "PDNS-WEAK-API-KEY",
            "severity": "HIGH",
            "line": kv.get("api-key", ("", 1))[1],
            "title": "Weak or missing PowerDNS API key",
            "detail": f"api=yes with api-key length {len(api_key)} (<16).",
        })

    axfr = kv.get("allow-axfr-ips", ("127.0.0.0/8", 1))[0]
    if "0.0.0.0/0" in axfr or "::/0" in axfr:
        findings.append({
            "rule_id": "PDNS-OPEN-AXFR",
            "severity": "HIGH",
            "line": kv.get("allow-axfr-ips", ("", 1))[1],
            "title": "Unrestricted zone transfer (allow-axfr-ips)",
            "detail": f"allow-axfr-ips='{axfr}' permits arbitrary AXFR.",
        })

    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="PowerDNS Authoritative pdns.conf Hardening Auditor")
    ap.add_argument("config", help="Path to pdns.conf")
    ap.add_argument("--version", default=None)
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    args = ap.parse_args()
    text = Path(args.config).read_text(encoding="utf-8")
    findings = audit_pdns(text, args.version)
    out = to_sarif("powerdns-auth-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings, "count": len(findings)}
    print(json.dumps(out, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
