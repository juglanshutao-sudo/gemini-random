"""Offline Kong Gateway kong.conf hardening auditor (CVE-2026-49975 / CVE-2026-47774)."""
from __future__ import annotations
import argparse, json, re, sys
from typing import Dict, List, Optional, Tuple

def to_sarif(tool_name: str, findings: list, target: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0"}},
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


def _parse_ver4(s: str) -> Optional[Tuple[int, int, int, int]]:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)(?:\.(\d+))?", s)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4) or 0)


def audit_config(text: str) -> List[Dict]:
    findings: List[Dict] = []
    kong_ver = None
    ver_line = 1
    h2_exposed = []
    admin_exposed = None
    ssl_verify_off = None
    weak_pg_pass = None

    for idx, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s:
            continue
        if s.startswith("#"):
            vm = re.search(r"kong[_\s-]?version\s*[:=]\s*([0-9]+\.[0-9]+\.[0-9]+(?:\.[0-9]+)?)", s, re.IGNORECASE)
            if vm and not kong_ver:
                kong_ver, ver_line = vm.group(1), idx
            continue
        if "=" not in s:
            continue
        k, v = [x.strip() for x in s.split("=", 1)]
        kl = k.lower()
        vl = v.strip().strip("'\"")
        if kl == "kong_version":
            kong_ver, ver_line = vl, idx
        elif kl.endswith("_listen"):
            if re.search(r"\bhttp2\b", vl, re.IGNORECASE) and re.search(r"(0\.0\.0\.0|\[::\])", vl):
                h2_exposed.append((kl, vl, idx))
            if kl == "admin_listen" and re.search(r"(0\.0\.0\.0|\[::\])", vl):
                admin_exposed = (vl, idx)
        elif kl in ("lua_ssl_verify_depth", "pg_ssl_verify") and vl.lower() in ("off", "false", "0"):
            ssl_verify_off = (kl, idx)
        elif kl == "pg_password" and (len(vl) < 14 or vl.lower() in ("kong", "changeme", "password", "postgres")):
            weak_pg_pass = idx

    if kong_ver:
        pv = _parse_ver4(kong_ver)
        if pv and (3, 14, 0, 0) <= pv <= (3, 14, 0, 5):
            findings.append({
                "rule_id": "KNG-001", "severity": "HIGH", "cve": "CVE-2026-49975",
                "title": "Kong Gateway 3.14.0.0-3.14.0.5 vulnerable to HTTP/2 Bomb DoS",
                "detail": f"Kong {kong_ver} is affected by CVE-2026-49975 / CVE-2026-47774 when HTTP/2 listeners are exposed.",
                "remediation": "Upgrade Kong Gateway past 3.14.0.5 or disable http2 on untrusted listeners.",
                "line": ver_line,
            })
    for kl, vl, lno in h2_exposed:
        findings.append({
            "rule_id": "KNG-002", "severity": "HIGH", "cve": "CVE-2026-47774",
            "title": f"Wildcard HTTP/2 listener enabled in {kl}",
            "detail": f"{kl} = {vl} exposes HTTP/2 to untrusted networks.",
            "remediation": "Upgrade Kong or remove `http2` from internet-facing *_listen directives until patched.",
            "line": lno,
        })
    if admin_exposed:
        findings.append({
            "rule_id": "KNG-003", "severity": "CRITICAL", "cve": "CWE-284",
            "title": "Kong Admin API exposed on wildcard interface",
            "detail": f"admin_listen = {admin_exposed[0]} binds the privileged Admin API on all interfaces.",
            "remediation": "Bind admin_listen strictly to 127.0.0.1:8001 or an authenticated mTLS admin subnet.",
            "line": admin_exposed[1],
        })
    if ssl_verify_off:
        findings.append({
            "rule_id": "KNG-004", "severity": "HIGH", "cve": "CWE-295",
            "title": f"TLS certificate verification disabled ({ssl_verify_off[0]})",
            "detail": "Disabling TLS verification exposes database/upstream traffic to MitM attacks.",
            "remediation": "Enable pg_ssl_verify = on and configure trusted CA certificates.",
            "line": ssl_verify_off[1],
        })
    if weak_pg_pass:
        findings.append({
            "rule_id": "KNG-005", "severity": "HIGH", "cve": "CWE-521",
            "title": "Weak or default PostgreSQL password in kong.conf",
            "detail": "pg_password is weak or shorter than 14 characters.",
            "remediation": "Rotate pg_password to a high-entropy secret injected via secrets manager.",
            "line": weak_pg_pass,
        })
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="Kong Gateway kong.conf hardening auditor (CVE-2026-49975)")
    ap.add_argument("config", help="Path to kong.conf")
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
        print(json.dumps(to_sarif("kong-gateway-h2bomb-hardening-auditor", findings, args.config), indent=2))
    else:
        print(json.dumps({"target": args.config, "findings": findings}, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
