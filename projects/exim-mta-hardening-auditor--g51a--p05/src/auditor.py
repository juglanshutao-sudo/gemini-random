"""Offline Exim MTA exim.conf Hardening Auditor (CVE-2026-45185 / CVE-2026-94056)."""

import argparse
import json
import re
import sys
from pathlib import Path

import ipaddress
import urllib.parse


def parse_version(v: str) -> tuple[int, int, int, int] | None:
    m = re.match(r"^\s*v?(\d+)\.(\d+)(?:\.(\d+))?(?:[-_~.]?(?:(rc|alpha|beta|m|pre)\.?(\d+)?))?", v.strip(), re.I)
    if not m:
        return None
    maj, mn = int(m.group(1)), int(m.group(2))
    pat = int(m.group(3)) if m.group(3) is not None else 0
    is_pre = 0 if m.group(4) else 1
    return (maj, mn, pat, is_pre)


def ver_lt(v: tuple[int, int, int, int], target: tuple[int, int, int]) -> bool:
    return (v[0], v[1], v[2], v[3]) < (target[0], target[1], target[2], 1)


def is_wildcard_bind(addr: str) -> bool:
    s = addr.strip().strip("\"'[]").split("%")[0].strip()
    if s in ("*", "0.0.0.0", "::", "0.0.0.0/0", "::/0"):
        return True
    try:
        if "/" in s:
            net = ipaddress.ip_network(s, strict=False)
            return net.prefixlen == 0
        ip = ipaddress.ip_address(s)
        return ip.is_unspecified
    except ValueError:
        return False


def strip_comment(line: str, marker: str = "#") -> str:
    in_q = None
    out = []
    for ch in line:
        if ch in ("\"", "'") and in_q is None:
            in_q = ch
        elif ch == in_q:
            in_q = None
        elif ch == marker and in_q is None:
            break
        out.append(ch)
    return "".join(out).strip()


def to_sarif(tool_name: str, target_path: str, findings: list[dict]) -> dict:
    seen_rules: dict[str, dict] = {}
    results = []
    uri = urllib.parse.quote(target_path, safe="/:.")
    for f in findings:
        rid = f["rule_id"]
        if rid not in seen_rules:
            seen_rules[rid] = {
                "id": rid,
                "name": rid,
                "shortDescription": {"text": f["title"]},
            }
        lvl = "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning"
        results.append({
            "ruleId": rid,
            "level": lvl,
            "message": {"text": f"{f['title']}: {f['detail']}"},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": uri},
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
                    "version": "1.0.0",
                    "rules": list(seen_rules.values()),
                }
            },
            "results": results,
        }],
    }



def audit_exim(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    cleaned: list[tuple[int, str]] = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        if not version_override:
            m = re.match(r"^\s*#\s*exim[_-]?version\s*[:=]\s*([0-9]+\.[0-9]+(?:\.[0-9]+)?(?:[-_~]?[A-Za-z0-9.]+)?)", raw, re.I)
            if m:
                ver_str = m.group(1)
        c = strip_comment(raw, "#")
        if c:
            cleaned.append((lineno, c))

    if ver_str:
        v = parse_version(ver_str)
        if v and ver_lt(v, (4, 99, 3)):
            findings.append({
                "rule_id": "EXIM-CVE-2026-45185-BDAT-UAF",
                "severity": "CRITICAL",
                "line": 1,
                "title": "Unpatched Exim < 4.99.3 (CVE-2026-45185 GnuTLS BDAT UAF RCE)",
                "detail": f"Detected Exim {ver_str}; upgrade to >= 4.100.1 (or disable chunking_advertise_hosts).",
            })
        elif v and ver_lt(v, (4, 100, 1)):
            findings.append({
                "rule_id": "EXIM-CVE-2026-94056-PROXY-LEAK",
                "severity": "HIGH",
                "line": 1,
                "title": "Unpatched Exim < 4.100.1 (CVE-2026-94056 Proxy-Protocol stack info leak)",
                "detail": f"Detected Exim {ver_str}; upgrade to >= 4.100.1.",
            })

    chunking_disabled = False
    for lineno, line in cleaned:
        if re.match(r"^chunking_advertise_hosts\s*=\s*$", line, re.I):
            chunking_disabled = True
        m_hp = re.match(r"^hosts_proxy\s*=\s*(.+)$", line, re.I)
        if m_hp:
            val = m_hp.group(1).strip()
            if any(is_wildcard_bind(tok) for tok in re.split(r"[:\s,]+", val) if tok):
                findings.append({
                    "rule_id": "EXIM-OPEN-HOSTS-PROXY",
                    "severity": "CRITICAL",
                    "line": lineno,
                    "title": "Wildcard hosts_proxy exposes Proxy-Protocol (CVE-2026-94056)",
                    "detail": f"hosts_proxy='{val}' trusts arbitrary proxies; restrict to explicit internal proxy IPs.",
                })
        m_rel = re.match(r"^hostlist\s+relay_from_hosts\s*=\s*(.+)$", line, re.I)
        if m_rel:
            val = m_rel.group(1).strip()
            if any(is_wildcard_bind(tok) for tok in re.split(r"[:\s,]+", val) if tok):
                findings.append({
                    "rule_id": "EXIM-OPEN-RELAY",
                    "severity": "CRITICAL",
                    "line": lineno,
                    "title": "Open SMTP relay in relay_from_hosts",
                    "detail": f"relay_from_hosts='{val}' allows unauthenticated wildcard relaying.",
                })
        m_tls = re.match(r"^tls_advertise_hosts\s*=\s*$", line, re.I)
        if m_tls:
            findings.append({
                "rule_id": "EXIM-TLS-DISABLED",
                "severity": "HIGH",
                "line": lineno,
                "title": "STARTTLS disabled (empty tls_advertise_hosts)",
                "detail": "Set tls_advertise_hosts = * with valid tls_certificate/tls_privatekey.",
            })
        if re.match(r"^chunking_advertise_hosts\s*=\s*\*", line, re.I):
            findings.append({
                "rule_id": "EXIM-CHUNKING-OPEN",
                "severity": "MEDIUM",
                "line": lineno,
                "title": "BDAT CHUNKING advertised globally (CVE-2026-45185 attack surface)",
                "detail": "Set chunking_advertise_hosts = (empty) unless explicitly required on patched Exim.",
            })
    _ = chunking_disabled
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="Exim MTA exim.conf Hardening Auditor")
    ap.add_argument("config")
    ap.add_argument("--version", default=None)
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    args = ap.parse_args()
    findings = audit_exim(Path(args.config).read_text(encoding="utf-8"), args.version)
    out = to_sarif("exim-mta-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings, "count": len(findings)}
    print(json.dumps(out, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
