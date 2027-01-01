"""Offline PowerDNS Authoritative Server pdns.conf Hardening Auditor V2 (SA-2026-14)."""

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



def is_pdns_vulnerable(v) -> bool:
    maj, mn, pat, is_pre = v
    if (maj, mn) == (4, 9):
        return ver_lt(v, (4, 9, 19))
    if (maj, mn) == (5, 0):
        return ver_lt(v, (5, 0, 9))
    if (maj, mn) == (5, 1):
        return ver_lt(v, (5, 1, 6))
    return (maj, mn) < (4, 9)


def _has_open_cidr(val: str) -> bool:
    for tok in re.split(r"[\s,]+", val.strip()):
        if not tok:
            continue
        try:
            net = ipaddress.ip_network(tok, strict=False)
            if net.prefixlen == 0:
                return True
        except ValueError:
            pass
    return False


def audit_pdns(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    kv: dict[str, tuple[str, int]] = {}
    ver_str = version_override

    for lineno, raw in enumerate(text.splitlines(), 1):
        if not version_override:
            m = re.match(r"^\s*#\s*pdns[_-]?version\s*[:=]\s*([0-9]+\.[0-9]+(?:\.[0-9]+)?(?:[-_~]?[A-Za-z0-9.]+)?)", raw, re.I)
            if m:
                ver_str = m.group(1)
        cleaned = strip_inline_comment(raw, "#")
        if "=" not in cleaned:
            continue
        if "+=" in cleaned and (cleaned.index("+=") < cleaned.index("=")):
            k, v = cleaned.split("+=", 1)
            key = k.strip().lower()
            prev = kv.get(key, ("", lineno))[0]
            joined = f"{prev},{unquote(v)}" if prev else unquote(v)
            kv[key] = (joined, lineno)
        else:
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
    if re.search(r"(^|,)\s*bind\s*(,|$)", launch) and autosec in ("yes", "true", "1"):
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
    if webserver in ("yes", "true", "1") and (is_wildcard_bind(ws_addr) or _has_open_cidr(ws_allow)):
        findings.append({
            "rule_id": "PDNS-CVE-2026-123758-WEBSERVER",
            "severity": "HIGH",
            "line": kv.get("webserver", ("", 1))[1],
            "title": "Internal webserver exposed broadly (CVE-2026-123758 HTTP DoS)",
            "detail": f"webserver-address='{ws_addr}' webserver-allow-from='{ws_allow}'; restrict to loopback/trusted ACL.",
        })

    api, api_ln = kv.get("api", ("no", 1))
    api_key = kv.get("api-key", ("", api_ln))[0].strip()
    if api.lower() in ("yes", "true", "1") and len(api_key) < 16:
        findings.append({
            "rule_id": "PDNS-WEAK-API-KEY",
            "severity": "HIGH",
            "line": kv.get("api-key", ("", api_ln))[1],
            "title": "Weak or missing PowerDNS API key",
            "detail": f"api=yes with api-key length {len(api_key)} (<16).",
        })

    axfr, axfr_ln = kv.get("allow-axfr-ips", ("127.0.0.0/8", 1))
    if _has_open_cidr(axfr):
        findings.append({
            "rule_id": "PDNS-OPEN-AXFR",
            "severity": "HIGH",
            "line": axfr_ln,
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
