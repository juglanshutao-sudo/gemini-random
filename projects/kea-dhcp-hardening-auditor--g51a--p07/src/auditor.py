"""Offline ISC Kea DHCP JSON Config Hardening Auditor (CVE-2026-3608)."""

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



def _strip_json_comments(text: str) -> str:
    out = []
    for raw in text.splitlines():
        out.append(strip_comment(raw, "#"))
    return "\n".join(out)


def _is_kea_vuln(v: tuple[int, int, int, int]) -> bool:
    if v[0] == 2 and v[1] == 6:
        return ver_lt(v, (2, 6, 5))
    if v[0] == 3 and v[1] == 0:
        return ver_lt(v, (3, 0, 2))
    return (v[0], v[1]) < (2, 6)


def audit_kea(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    for raw in text.splitlines():
        if not version_override:
            m = re.match(r"^\s*(?:#|//)\s*kea[_-]?version\s*[:=]\s*([0-9]+\.[0-9]+(?:\.[0-9]+)?)", raw, re.I)
            if m:
                ver_str = m.group(1)

    if ver_str:
        v = parse_version(ver_str)
        if v and _is_kea_vuln(v):
            findings.append({
                "rule_id": "KEA-CVE-2026-3608-SOCKET-OVERFLOW",
                "severity": "CRITICAL",
                "line": 1,
                "title": "Unpatched ISC Kea vulnerable to CVE-2026-3608 API/HA stack overflow DoS",
                "detail": f"Detected Kea {ver_str}; upgrade to >= 2.6.5 or >= 3.0.2.",
            })

    try:
        cfg = json.loads(_strip_json_comments(text))
    except json.JSONDecodeError as exc:
        findings.append({
            "rule_id": "KEA-INVALID-JSON",
            "severity": "MEDIUM",
            "line": exc.lineno,
            "title": "Invalid Kea JSON configuration",
            "detail": str(exc),
        })
        return findings

    ca = cfg.get("Control-agent")
    if isinstance(ca, dict):
        host = str(ca.get("http-host", "127.0.0.1"))
        if is_wildcard_bind(host):
            findings.append({
                "rule_id": "KEA-CTRL-AGENT-WILDCARD-HOST",
                "severity": "CRITICAL",
                "line": 1,
                "title": "kea-ctrl-agent bound to wildcard interface (CVE-2026-3608 exposure)",
                "detail": f"http-host='{host}' exposes the control API socket; bind to 127.0.0.1.",
            })
        if not ca.get("authentication"):
            findings.append({
                "rule_id": "KEA-CTRL-AGENT-NO-AUTH",
                "severity": "HIGH",
                "line": 1,
                "title": "kea-ctrl-agent lacks HTTP authentication",
                "detail": "Configure authentication.clients with strong credentials or mTLS.",
            })
        if not ca.get("cert-file") or not ca.get("key-file") or not ca.get("cert-required", False):
            findings.append({
                "rule_id": "KEA-CTRL-AGENT-NO-MTLS",
                "severity": "HIGH",
                "line": 1,
                "title": "kea-ctrl-agent lacks mutual TLS (cert-file/key-file/cert-required)",
                "detail": "Enable TLS and set cert-required: true to restrict API callers.",
            })

    for section_key in ("Dhcp4", "Dhcp6"):
        sec = cfg.get(section_key)
        if isinstance(sec, dict):
            for hook in sec.get("hooks-libraries", []):
                if not isinstance(hook, dict):
                    continue
                if "libdhcp_ha" in str(hook.get("library", "")):
                    ha_list = hook.get("parameters", {}).get("high-availability", [])
                    for ha in ha_list:
                        for peer in ha.get("peers", []):
                            url = str(peer.get("url", ""))
                            if url.lower().startswith("http://"):
                                findings.append({
                                    "rule_id": "KEA-HA-PLAINTEXT-PEER",
                                    "severity": "HIGH",
                                    "line": 1,
                                    "title": "Kea HA peer listener uses plaintext HTTP (CVE-2026-3608 risk)",
                                    "detail": f"Peer URL '{url}' lacks TLS; switch to https:// with trust-anchor.",
                                })
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="ISC Kea DHCP Hardening Auditor")
    ap.add_argument("config")
    ap.add_argument("--version", default=None)
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    args = ap.parse_args()
    findings = audit_kea(Path(args.config).read_text(encoding="utf-8"), args.version)
    out = to_sarif("kea-dhcp-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings, "count": len(findings)}
    print(json.dumps(out, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
