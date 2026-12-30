#!/usr/bin/env python3
"""Static security auditor for etcd etcd.conf.yml (TLS, mTLS client-cert-auth, peer TLS, pprof)."""

import re
from pathlib import Path
from typing import Dict, List

import yaml


SEV_ORDER = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SARIF_LEVEL = {"INFO": "note", "LOW": "note", "MEDIUM": "warning", "HIGH": "error", "CRITICAL": "error"}


def strip_inline_comment(line: str, markers=("#",)) -> str:
    in_sq = False
    in_dq = False
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
        elif not in_sq and not in_dq:
            for m in markers:
                if line.startswith(m, i):
                    return line[:i].strip()
        i += 1
    return line.strip()


def to_sarif(tool_name: str, file_path: str, findings):
    rules = {}
    results = []
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules:
            rules[rid] = {
                "id": rid,
                "shortDescription": {"text": f["message"]},
                "defaultConfiguration": {"level": SARIF_LEVEL.get(f["severity"], "warning")},
            }
        results.append({
            "ruleId": rid,
            "level": SARIF_LEVEL.get(f["severity"], "warning"),
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": file_path},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "rules": list(rules.values())}},
            "results": results,
        }],
    }


def cli_main(tool_name: str, audit_fn):
    import argparse, json, sys
    ap = argparse.ArgumentParser(description=tool_name)
    ap.add_argument("config_path", help="Path to configuration file")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    ap.add_argument("--fail-on", choices=["NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"], default="HIGH")
    args = ap.parse_args()
    p = Path(args.config_path)
    if not p.is_file():
        print(f"Error: file not found: {args.config_path}", file=sys.stderr)
        sys.exit(2)
    text = p.read_text(encoding="utf-8", errors="replace")
    findings = audit_fn(text)
    if args.format == "json":
        print(json.dumps({"tool": tool_name, "file": args.config_path, "findings": findings}, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(tool_name, args.config_path, findings), indent=2))
    else:
        if not findings:
            print(f"[{tool_name}] PASS: 0 security findings in {args.config_path}")
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")
    if args.fail_on != "NONE":
        thresh = SEV_ORDER[args.fail_on]
        if any(SEV_ORDER.get(f["severity"], 0) >= thresh for f in findings):
            sys.exit(1)
    sys.exit(0)



def _find_line(text: str, key: str) -> int:
    pat = re.compile(rf"^\s*{re.escape(key)}\s*:", re.M)
    m = pat.search(text)
    if not m:
        return 1
    return text.count("\n", 0, m.start()) + 1


def _as_bool(val) -> bool:
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in ("true", "yes", "1", "on")


def audit_etcd_yaml(text: str) -> List[Dict]:
    findings: List[Dict] = []
    try:
        cfg = yaml.safe_load(text) or {}
    except yaml.YAMLError as e:
        return [{"rule_id": "ETCD-PARSE-001", "severity": "HIGH", "line": 1, "message": f"Invalid YAML: {e}"}]
    if not isinstance(cfg, dict):
        return [{"rule_id": "ETCD-PARSE-002", "severity": "HIGH", "line": 1, "message": "Root YAML document must be a mapping."}]

    client_sec = cfg.get("client-transport-security") or {}
    peer_sec = cfg.get("peer-transport-security") or {}

    # 1. Plaintext http:// in listen/advertise URLs
    for url_key in ("listen-client-urls", "advertise-client-urls", "listen-peer-urls", "initial-advertise-peer-urls"):
        raw_urls = str(cfg.get(url_key, "") or "")
        for u in [x.strip() for x in raw_urls.split(",") if x.strip()]:
            if u.lower().startswith("http://"):
                sev = "CRITICAL" if "0.0.0.0" in u or "[::]" in u or "peer" in url_key else "HIGH"
                findings.append({"rule_id": "ETCD-TLS-001", "severity": sev, "line": _find_line(text, url_key),
                                 "message": f"Plaintext HTTP endpoint {u} configured in {url_key}; enforce https://."})

    # 2. Client mTLS cert auth
    if not _as_bool(client_sec.get("client-cert-auth", False)):
        findings.append({"rule_id": "ETCD-AUTH-001", "severity": "CRITICAL", "line": _find_line(text, "client-transport-security"),
                         "message": "client-transport-security.client-cert-auth is not enabled (clients not authenticated via mTLS)."})
    if _as_bool(client_sec.get("auto-tls", False)):
        findings.append({"rule_id": "ETCD-TLS-002", "severity": "HIGH", "line": _find_line(text, "auto-tls"),
                         "message": "client-transport-security.auto-tls: true uses self-signed certificates; use managed CA certs."})
    if not client_sec.get("trusted-ca-file") and _as_bool(client_sec.get("client-cert-auth", False)):
        findings.append({"rule_id": "ETCD-AUTH-002", "severity": "HIGH", "line": _find_line(text, "client-transport-security"),
                         "message": "client-cert-auth enabled without trusted-ca-file."})

    # 3. Peer mTLS cert auth
    if not _as_bool(peer_sec.get("client-cert-auth", False)):
        findings.append({"rule_id": "ETCD-PEER-001", "severity": "HIGH", "line": _find_line(text, "peer-transport-security"),
                         "message": "peer-transport-security.client-cert-auth is not enabled for cluster peer traffic."})
    if _as_bool(peer_sec.get("auto-tls", False)):
        findings.append({"rule_id": "ETCD-PEER-002", "severity": "HIGH", "line": _find_line(text, "peer-transport-security"),
                         "message": "peer-transport-security.auto-tls: true uses self-signed peer certs."})

    # 4. TLS min version and cipher suites
    tls_min = str(cfg.get("tls-min-version", "") or "")
    if tls_min and tls_min.lower() in ("tls1.0", "tls1.1", "tlsv1.0", "tlsv1.1"):
        findings.append({"rule_id": "ETCD-TLS-003", "severity": "HIGH", "line": _find_line(text, "tls-min-version"),
                         "message": f"Weak tls-min-version: {tls_min}; require TLS1.2 or TLS1.3."})

    ciphers = cfg.get("cipher-suites") or []
    if isinstance(ciphers, list):
        weak_c = [c for c in ciphers if re.search(r"(RC4|3DES|DES|CBC_SHA$|EXPORT|NULL)", str(c), re.I)]
        if weak_c:
            findings.append({"rule_id": "ETCD-TLS-004", "severity": "HIGH", "line": _find_line(text, "cipher-suites"),
                             "message": f"Weak TLS cipher-suites configured: {', '.join(map(str, weak_c))}."})

    # 5. Production debug/pprof exposure
    if _as_bool(cfg.get("enable-pprof", False)):
        findings.append({"rule_id": "ETCD-DEBUG-001", "severity": "MEDIUM", "line": _find_line(text, "enable-pprof"),
                         "message": "enable-pprof: true exposes runtime profiling endpoints in production."})

    return findings


if __name__ == "__main__":
    cli_main("etcd-config-yaml-security-auditor", audit_etcd_yaml)
