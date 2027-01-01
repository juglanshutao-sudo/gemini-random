"""Offline Rsyslog rsyslog.conf Hardening Auditor V2 (CVE-2026-151656 / CVE-2026-151658)."""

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



def audit_rsyslog(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    has_priv_drop = False
    has_tls_driver = False
    tls_mode_enabled = False
    has_tcp_listener = False

    for lineno, raw in enumerate(text.splitlines(), 1):
        if not version_override:
            m = re.match(r"^\s*#\s*rsyslog[_-]?version\s*[:=]\s*([0-9]+\.[0-9]+(?:\.[0-9]+)?(?:[-_~]?[A-Za-z0-9.]+)?)", raw, re.I)
            if m:
                ver_str = m.group(1)
        line = strip_comment(raw, "#")
        if not line:
            continue
        low = line.lower()
        # Token-bounded omusrmsg check (no FP on /var/log/omusrmsg-audit.log)
        if re.search(r"""(?:^|\s):omusrmsg:|action\s*\([^)]*type\s*=\s*["']?omusrmsg["']?""", low):
            findings.append({
                "rule_id": "RSYSLOG-CVE-2026-151656-OMUSRMSG-LPE",
                "severity": "CRITICAL",
                "line": lineno,
                "title": "omusrmsg action enabled (CVE-2026-151656 root arbitrary file overwrite LPE)",
                "detail": "Remove ':omusrmsg:*' / action(type='omusrmsg') or upgrade to patched rsyslog >= 8.2612.0.",
            })
        if re.match(r"^\s*\$privdroptouser\s+\S+", low) or re.search(r"\bglobal\s*\([^)]*privdroptouser\s*=", low):
            has_priv_drop = True
        if re.search(r"""streamdriver\.?name\s*=\s*["']?(?:gtls|ossl)["']?|\$defaultnetstreamdriver\s+(?:gtls|ossl)\b""", low):
            has_tls_driver = True
        if re.search(r"""streamdriver\.?mode\s*=\s*["']?1["']?|\$defaultnetstreamdrivermode\s+1\b""", low):
            tls_mode_enabled = True
        if re.search(r"""streamdriver\.?mode\s*=\s*["']?0["']?|\$defaultnetstreamdrivermode\s+0\b""", low):
            tls_mode_enabled = False
        if re.search(r"""(?:load|type)\s*=\s*["']?imudp["']?|^\s*\$udpserverrun\b""", low):
            findings.append({
                "rule_id": "RSYSLOG-PLAINTEXT-UDP-LISTENER",
                "severity": "HIGH",
                "line": lineno,
                "title": "Unencrypted UDP syslog listener enabled (CVE-2026-151658 DoS / spoofing)",
                "detail": "Replace imudp with TLS-authenticated imtcp (gtls/ossl, Mode=1) and PermittedPeer.",
            })
        if re.search(r"""(?:load|type)\s*=\s*["']?imtcp["']?|^\s*\$inputtcpserverrun\b""", low):
            has_tcp_listener = True
        if re.search(r"""streamdriver\.?authmode\s*[= ]\s*["']?anon["']?""", low):
            findings.append({
                "rule_id": "RSYSLOG-TLS-ANON-AUTH",
                "severity": "HIGH",
                "line": lineno,
                "title": "Rsyslog TLS StreamDriverAuthMode set to anon",
                "detail": "Use x509/name or x509/certvalid with PermittedPeer instead of anon.",
            })

    if ver_str:
        v = parse_version(ver_str)
        if v and ver_lt(v, (8, 2612, 0)):
            findings.insert(0, {
                "rule_id": "RSYSLOG-CVE-2026-151656-151658-VERSION",
                "severity": "CRITICAL",
                "line": 1,
                "title": "Unpatched Rsyslog release (CVE-2026-151656 LPE / CVE-2026-151658 DoS)",
                "detail": f"Detected rsyslog {ver_str}; apply vendor security update (>= 8.2612.0).",
            })
    if has_tcp_listener and not (has_tls_driver and tls_mode_enabled):
        findings.append({
            "rule_id": "RSYSLOG-REMOTE-NO-TLS",
            "severity": "HIGH",
            "line": 1,
            "title": "Remote TCP syslog listener lacks active TLS (requires gtls/ossl + Mode=1)",
            "detail": "Enable gtls or ossl StreamDriver AND set StreamDriver.Mode='1'.",
        })
    if not has_priv_drop:
        findings.append({
            "rule_id": "RSYSLOG-NO-PRIVDROP",
            "severity": "HIGH",
            "line": 1,
            "title": "Rsyslog runs as root without $PrivDropToUser",
            "detail": "Set $PrivDropToUser syslog and $PrivDropToGroup syslog to limit LPE blast radius.",
        })
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="Rsyslog rsyslog.conf Hardening Auditor")
    ap.add_argument("config")
    ap.add_argument("--version", default=None)
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    args = ap.parse_args()
    findings = audit_rsyslog(Path(args.config).read_text(encoding="utf-8"), args.version)
    out = to_sarif("rsyslog-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings, "count": len(findings)}
    print(json.dumps(out, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
