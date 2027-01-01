"""Offline Asterisk pjsip.conf Hardening Auditor V2 (CVE-2026-57187)."""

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
    s = s.replace("[", "").replace("]", "")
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
    esc = False
    for ch in line:
        if esc:
            out.append(ch)
            esc = False
            continue
        if ch == "\\":
            out.append(ch)
            esc = True
            continue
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
            seen_rules[rid] = {"id": rid, "name": rid, "shortDescription": {"text": f["title"]}}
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
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(seen_rules.values())}},
            "results": results,
        }],
    }



def _is_asterisk_vuln(ver_str: str) -> bool:
    m_cert = re.match(r"^\s*(\d+)\.(\d+)-cert(\d+)", ver_str.strip(), re.I)
    if m_cert:
        maj, mn, cert = int(m_cert.group(1)), int(m_cert.group(2)), int(m_cert.group(3))
        if maj == 20 and mn == 7:
            return cert < 11
        if maj == 22 and mn == 8:
            return cert < 3
    v = parse_version(ver_str)
    if not v:
        return False
    maj = v[0]
    if maj == 20:
        return ver_lt(v, (20, 20, 1))
    if maj == 21:
        return ver_lt(v, (21, 12, 3))
    if maj == 22:
        return ver_lt(v, (22, 10, 1))
    if maj == 23:
        return ver_lt(v, (23, 4, 1))
    return maj < 20


def audit_asterisk(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    section = ""
    for lineno, raw in enumerate(text.splitlines(), 1):
        if not version_override:
            m = re.match(r"^\s*[;#]\s*asterisk[_-]?version\s*[:=]\s*([0-9]+\.[0-9]+(?:\.[0-9]+)?(?:[-_~]?[A-Za-z0-9.]+)?)", raw, re.I)
            if m:
                ver_str = m.group(1)
        line = strip_comment(raw, ";")
        if not line:
            continue
        ms = re.match(r"^\[([^\]]+)\]$", line)
        if ms:
            section = ms.group(1).strip().lower()
            continue
        if "=" not in line:
            continue
        k, val = [x.strip() for x in line.split("=", 1)]
        val_clean = val.strip().strip("\"'")
        kl, vl = k.lower(), val_clean.lower()
        if kl == "protocol" and vl in ("udp", "tcp"):
            findings.append({
                "rule_id": "ASTERISK-PLAINTEXT-SIP-TRANSPORT",
                "severity": "HIGH",
                "line": lineno,
                "title": f"Unencrypted PJSIP transport protocol '{vl}' in [{section}]",
                "detail": "Prefer protocol=tls to encrypt SIP signaling and mitigate TCP/UDP exposure.",
            })
        elif kl == "allow_guest" and vl in ("yes", "true", "1"):
            findings.append({
                "rule_id": "ASTERISK-ALLOW-GUEST",
                "severity": "CRITICAL",
                "line": lineno,
                "title": "Anonymous guest SIP calls enabled (allow_guest=yes)",
                "detail": "Set allow_guest=no to block unauthenticated SIP toll fraud and INVITE floods.",
            })
        elif kl == "password" and (len(val_clean) < 14 or vl in ("password", "secret", "1234", "asterisk")):
            findings.append({
                "rule_id": "ASTERISK-WEAK-AUTH-PASSWORD",
                "severity": "HIGH",
                "line": lineno,
                "title": "Weak PJSIP authentication password",
                "detail": f"Password in [{section}] is shorter than 14 characters or uses a default word.",
            })
        elif kl == "permit" and any(is_wildcard_bind(t) for t in val_clean.split(",")):
            findings.append({
                "rule_id": "ASTERISK-OPEN-ACL-PERMIT",
                "severity": "HIGH",
                "line": lineno,
                "title": "Wildcard SIP ACL permit rule",
                "detail": f"permit='{val_clean}' in [{section}] allows SIP traffic from any IP.",
            })

    if ver_str and _is_asterisk_vuln(ver_str):
        findings.insert(0, {
            "rule_id": "ASTERISK-CVE-2026-57187-PJSIP-UAF",
            "severity": "HIGH",
            "line": 1,
            "title": "Unpatched Asterisk PJSIP TCP/SDP heap-UAF (CVE-2026-57187)",
            "detail": f"Detected Asterisk {ver_str}; upgrade to >= 20.20.1 / 21.12.3 / 22.10.1 / 23.4.1 (or certified 20.7-cert11 / 22.8-cert3).",
        })
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="Asterisk pjsip.conf Hardening Auditor")
    ap.add_argument("config")
    ap.add_argument("--version", default=None)
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    args = ap.parse_args()
    findings = audit_asterisk(Path(args.config).read_text(encoding="utf-8"), args.version)
    out = to_sarif("asterisk-pjsip-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings, "count": len(findings)}
    print(json.dumps(out, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
