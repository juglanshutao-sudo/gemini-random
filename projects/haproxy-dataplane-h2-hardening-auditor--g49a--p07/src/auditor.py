"""Offline HAProxy / Data Plane API hardening auditor (V2, CVE-2026-109575, CVE-2026-110353)."""
from __future__ import annotations
import argparse, json, re, sys
from typing import Dict, List, Optional, Tuple

def strip_unquoted_comment(line: str, markers: str = "#") -> str:
    in_s = False
    in_d = False
    for i, ch in enumerate(line):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch in markers and not in_s and not in_d:
            return line[:i]
    return line


def to_sarif(tool_name: str, findings: list, target: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0"}},
            "results": [{
                "ruleId": f["rule_id"],
                "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
                "message": {"text": f"{f['title']} ({f['cve']}): {f['detail']} Remediation: {f['remediation']}"},
                "locations": [{"physicalLocation": {
                    "artifactLocation": {"uri": target},
                    "region": {"startLine": max(1, int(f.get("line", 1)))}
                }}]
            } for f in findings]
        }]
    }


def _parse_ver(s: str) -> Optional[Tuple[int, int, int, bool]]:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)(?:[-.](?:rc|dev|alpha|beta|pre)[\w.-]*)?", s, re.IGNORECASE)
    if not m:
        return None
    pre = bool(re.search(r"[-.](?:rc|dev|alpha|beta|pre)", m.group(0), re.IGNORECASE))
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), pre


def audit_config(text: str) -> List[Dict]:
    findings: List[Dict] = []
    hap_ver, hap_line = None, 1
    dp_ver, dp_line = None, 1
    has_mtls = False
    has_http_or_unix_dp = False
    has_h2_bind = None
    http_req_timeout_s = None
    section = "global"
    sec_stats_enabled: Dict[str, int] = {}
    sec_stats_auth: Dict[str, bool] = {}

    for idx, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s:
            continue
        if s.startswith("#"):
            m1 = re.search(r"haproxy[_\s-]?version\s*[:=]\s*([0-9]+\.[0-9]+\.[0-9]+[^\s]*)", s, re.IGNORECASE)
            if m1:
                hap_ver, hap_line = m1.group(1), idx
            m2 = re.search(r"dataplaneapi[_\s-]?version\s*[:=]\s*([0-9]+\.[0-9]+\.[0-9]+[^\s]*)", s, re.IGNORECASE)
            if m2:
                dp_ver, dp_line = m2.group(1), idx
            continue
        code = strip_unquoted_comment(raw, "#").strip()
        if not code:
            continue
        sec_m = re.match(r"^(global|defaults|frontend|backend|listen)(?:\s+(\S+))?", code, re.IGNORECASE)
        if sec_m:
            section = f"{sec_m.group(1).lower()}:{sec_m.group(2) or ''}"
            continue
        if re.search(r"\b(tls_ca|client_ca_file|verify\s+required)\b", code, re.IGNORECASE):
            has_mtls = True
        if re.search(r"\b(scheme\s*:\s*(http|unix)|--scheme=(http|unix)|socket_path\s*:)", code, re.IGNORECASE):
            has_http_or_unix_dp = True
        if re.search(r"^bind\b.*\balpn\b.*\bh2\b", code, re.IGNORECASE):
            has_h2_bind = idx
        tm = re.match(r"^timeout\s+http-request\s+(\d+)(ms|s|m|h|d)?\b", code, re.IGNORECASE)
        if tm:
            val, unit = int(tm.group(1)), (tm.group(2) or "ms").lower()
            mult = {"ms": 0.001, "s": 1.0, "m": 60.0, "h": 3600.0, "d": 86400.0}[unit]
            http_req_timeout_s = val * mult
        if re.match(r"^stats\s+enable\b", code, re.IGNORECASE):
            sec_stats_enabled[section] = idx
        elif re.match(r"^no\s+stats\s+auth\b", code, re.IGNORECASE):
            sec_stats_auth[section] = False
        elif re.match(r"^stats\s+auth\b", code, re.IGNORECASE):
            sec_stats_auth[section] = True

    if dp_ver:
        pv = _parse_ver(dp_ver)
        if pv and (2, 2, 0) <= pv[:3] and (pv[:3] <= (3, 4, 3) or (pv[:3] == (3, 4, 4) and pv[3])):
            if has_mtls and has_http_or_unix_dp:
                findings.append({
                    "rule_id": "HAP-001", "severity": "CRITICAL", "cve": "CVE-2026-109575",
                    "title": "Data Plane API mTLS + HTTP/UNIX listener auth bypass (CVSS 9.8)",
                    "detail": f"Data Plane API {dp_ver} with mTLS alongside HTTP/UNIX listener accepts unauthenticated config changes.",
                    "remediation": "Upgrade Data Plane API past 3.4.3 and disable HTTP/UNIX listeners when mTLS is active.",
                    "line": dp_line,
                })
    if hap_ver:
        pv = _parse_ver(hap_ver)
        if pv and (3, 2, 0) <= pv[:3] and (pv[:3] < (3, 4, 6) or (pv[:3] == (3, 4, 6) and pv[3])):
            findings.append({
                "rule_id": "HAP-002", "severity": "HIGH", "cve": "CVE-2026-110353",
                "title": "HAProxy < 3.4.6 vulnerable to HTTP/2 truncated PING CPU exhaustion DoS",
                "detail": f"HAProxy {hap_ver} is affected by CVE-2026-110353 when HTTP/2 is exposed.",
                "remediation": "Upgrade HAProxy to 3.4.6+ or disable HTTP/2 on untrusted frontends.",
                "line": hap_line,
            })
    if has_h2_bind and (http_req_timeout_s is None or http_req_timeout_s > 15.0):
        findings.append({
            "rule_id": "HAP-003", "severity": "MEDIUM", "cve": "CVE-2026-110353",
            "title": "HTTP/2 frontend missing tight timeout http-request mitigation",
            "detail": f"HTTP/2 bind lacks timeout http-request <= 15s (current: {http_req_timeout_s}s), amplifying PING spin DoS.",
            "remediation": "Set `timeout http-request 10s` in defaults/frontend.",
            "line": has_h2_bind,
        })
    for sec, lno in sec_stats_enabled.items():
        if not sec_stats_auth.get(sec, False):
            findings.append({
                "rule_id": "HAP-004", "severity": "HIGH", "cve": "CWE-306",
                "title": f"HAProxy stats UI enabled without authentication in {sec}",
                "detail": f"`stats enable` in {sec} lacks a scoped `stats auth` directive.",
                "remediation": "Add `stats auth <user>:<strong-pass>` in the same section.",
                "line": lno,
            })
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="HAProxy / Data Plane API hardening auditor")
    ap.add_argument("config", help="Path to haproxy.cfg or dataplane config")
    ap.add_argument("--sarif", action="store_true")
    args = ap.parse_args()
    try:
        with open(args.config, "r", encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        print(f"Error reading {args.config}: {e}", file=sys.stderr)
        return 1
    findings = audit_config(text)
    if args.sarif:
        print(json.dumps(to_sarif("haproxy-dataplane-h2-hardening-auditor", findings, args.config), indent=2))
    else:
        print(json.dumps({"target": args.config, "findings": findings}, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
