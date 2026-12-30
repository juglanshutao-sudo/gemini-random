"""etcd etcd.conf.yml TLS, mTLS & RBAC Security Auditor V2 (YAML list/str, dict type guards, RBAC/metrics/CORS)."""
from __future__ import annotations
import re
import yaml
import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List

SEV_ORDER = {"NONE": 0, "INFO": 1, "LOW": 2, "MEDIUM": 3, "HIGH": 4, "CRITICAL": 5}
SARIF_LEVEL = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note", "INFO": "note"}
SARIF_SEC_SCORE = {"CRITICAL": "9.0", "HIGH": "7.5", "MEDIUM": "5.0", "LOW": "3.0", "INFO": "1.0"}


def strip_inline_comment(line: str, markers=("#",), preserve_hash_after_nonspace: bool = False) -> str:
    in_single = False
    in_double = False
    escaped = False
    for i, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and (in_single or in_double):
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif not in_single and not in_double:
            for m in markers:
                if line.startswith(m, i):
                    if m == "#" and preserve_hash_after_nonspace and i > 0 and not line[i - 1].isspace():
                        continue
                    return line[:i].strip()
    return line.strip()


def to_sarif(tool_name: str, config_path: str, findings: List[Dict], rule_catalog: Dict[str, str]) -> Dict:
    rules_map = {}
    results = []
    uri = Path(config_path).as_posix()
    for f in findings:
        rid = f["rule_id"]
        sev = f["severity"]
        if rid not in rules_map:
            rules_map[rid] = {
                "id": rid,
                "shortDescription": {"text": rule_catalog.get(rid, f["message"])},
                "properties": {"security-severity": SARIF_SEC_SCORE.get(sev, "5.0")},
            }
        results.append({
            "ruleId": rid,
            "level": SARIF_LEVEL.get(sev, "warning"),
            "message": {"text": f["message"]},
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
            "tool": {"driver": {"name": tool_name, "semanticVersion": "2.0.0", "rules": list(rules_map.values())}},
            "results": results,
        }],
    }


def cli_main(tool_name: str, audit_fn, rule_catalog: Dict[str, str], argv=None) -> int:
    parser = argparse.ArgumentParser(description=f"{tool_name} - Static Security Configuration Auditor")
    parser.add_argument("config_file", help="Path to configuration file to audit")
    parser.add_argument("--format", choices=["json", "sarif", "text"], default="text")
    parser.add_argument("--fail-on", choices=["NONE", "INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"], default="HIGH")
    args = parser.parse_args(argv)
    p = Path(args.config_file)
    if not p.is_file():
        print(f"Error: file not found: {args.config_file}", file=sys.stderr)
        return 2
    text = p.read_text(encoding="utf-8", errors="replace")
    findings = audit_fn(text)
    if args.format == "sarif":
        print(json.dumps(to_sarif(tool_name, args.config_file, findings, rule_catalog), indent=2))
    elif args.format == "json":
        print(json.dumps({"tool": tool_name, "file": args.config_file, "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")
        if not findings:
            print("OK: no security findings.")
    thresh = SEV_ORDER[args.fail_on]
    if thresh > 0 and any(SEV_ORDER.get(f["severity"], 0) >= thresh for f in findings):
        return 1
    return 0


RULE_CATALOG = {
    "ETCD-PARSE-001": "Invalid YAML syntax in etcd configuration.",
    "ETCD-PARSE-002": "Invalid YAML structure (expected mapping).",
    "ETCD-TLS-001": "Plaintext HTTP listener/advertise URL configured.",
    "ETCD-TLS-002": "Weak minimum TLS version configured.",
    "ETCD-TLS-003": "Weak or non-PFS cipher suite permitted.",
    "ETCD-AUTH-001": "Client mTLS authentication (client-cert-auth) is disabled.",
    "ETCD-AUTH-002": "client-cert-auth enabled without trusted-ca-file.",
    "ETCD-AUTH-003": "auto-tls self-signed client certificates enabled.",
    "ETCD-PEER-001": "Peer mTLS authentication (peer-client-cert-auth) is disabled.",
    "ETCD-PEER-002": "peer-auto-tls self-signed peer certificates enabled.",
    "ETCD-RBAC-001": "Insecure simple auth-token mode configured instead of signed JWT.",
    "ETCD-NET-001": "Wildcard CORS or plaintext metrics endpoint exposed.",
    "ETCD-SAFETY-001": "Unsafe durability or cluster-reconfig flag enabled.",
}


def _find_line(text: str, key: str, after_key: str | None = None) -> int:
    start = 0
    if after_key:
        m0 = re.search(rf"^\s*{re.escape(after_key)}\s*:", text, re.M)
        if m0:
            start = m0.end()
    m = re.search(rf"^\s*{re.escape(key)}\s*:", text[start:], re.M)
    if not m:
        return 1
    return text.count("\n", 0, start + m.start()) + 1


def _as_bool(val, default=False) -> bool:
    if isinstance(val, bool):
        return val
    if val is None:
        return default
    return str(val).strip().lower() in ("true", "yes", "1", "on")


def _as_str_list(val) -> List[str]:
    if val is None:
        return []
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    return [x.strip() for x in str(val).split(",") if x.strip()]


def audit_etcd_yaml(text: str) -> List[Dict]:
    findings: List[Dict] = []
    try:
        cfg = yaml.safe_load(text) or {}
    except Exception as e:
        return [{"rule_id": "ETCD-PARSE-001", "severity": "HIGH", "line": 1, "message": f"Invalid YAML: {e}"}]
    if not isinstance(cfg, dict):
        return [{"rule_id": "ETCD-PARSE-002", "severity": "HIGH", "line": 1, "message": "Root YAML document must be a mapping."}]

    # Plaintext HTTP URLs (both list and comma-separated string)
    for url_key in ("listen-client-urls", "advertise-client-urls", "listen-peer-urls", "initial-advertise-peer-urls", "listen-client-http-urls"):
        urls = _as_str_list(cfg.get(url_key))
        ln = _find_line(text, url_key)
        for u in urls:
            if u.lower().startswith("http://"):
                sev = "CRITICAL" if ("0.0.0.0" in u or "[::]" in u) else "HIGH"
                findings.append({"rule_id": "ETCD-TLS-001", "severity": sev, "line": ln,
                                 "message": f"Plaintext HTTP URL in {url_key}: {u}; use https://."})

    # Client transport security
    raw_client = cfg.get("client-transport-security")
    if raw_client is not None and not isinstance(raw_client, dict):
        findings.append({"rule_id": "ETCD-PARSE-002", "severity": "HIGH", "line": _find_line(text, "client-transport-security"),
                         "message": "client-transport-security must be a YAML mapping."})
        client_tls = {}
    else:
        client_tls = raw_client or {}

    if not _as_bool(client_tls.get("client-cert-auth"), False):
        findings.append({"rule_id": "ETCD-AUTH-001", "severity": "CRITICAL", "line": _find_line(text, "client-cert-auth", "client-transport-security"),
                         "message": "client-transport-security.client-cert-auth is disabled; mTLS not enforced."})
    elif not client_tls.get("trusted-ca-file"):
        findings.append({"rule_id": "ETCD-AUTH-002", "severity": "HIGH", "line": _find_line(text, "client-transport-security"),
                         "message": "client-cert-auth enabled without trusted-ca-file."})

    if _as_bool(client_tls.get("auto-tls"), False):
        findings.append({"rule_id": "ETCD-AUTH-003", "severity": "HIGH", "line": _find_line(text, "auto-tls", "client-transport-security"),
                         "message": "client-transport-security.auto-tls enabled (self-signed certs bypass CA trust)."})

    # Peer transport security
    raw_peer = cfg.get("peer-transport-security")
    if raw_peer is not None and not isinstance(raw_peer, dict):
        findings.append({"rule_id": "ETCD-PARSE-002", "severity": "HIGH", "line": _find_line(text, "peer-transport-security"),
                         "message": "peer-transport-security must be a YAML mapping."})
        peer_tls = {}
    else:
        peer_tls = raw_peer or {}

    if not _as_bool(peer_tls.get("client-cert-auth"), False):
        findings.append({"rule_id": "ETCD-PEER-001", "severity": "HIGH", "line": _find_line(text, "peer-transport-security"),
                         "message": "peer-transport-security.client-cert-auth is disabled; peer mTLS not enforced."})
    if _as_bool(peer_tls.get("auto-tls"), False):
        findings.append({"rule_id": "ETCD-PEER-002", "severity": "HIGH", "line": _find_line(text, "auto-tls", "peer-transport-security"),
                         "message": "peer-transport-security.auto-tls enabled (self-signed peer certs)."})

    # TLS min version & cipher suites (string or list)
    min_ver = str(cfg.get("tls-min-version", "") or "").strip()
    if min_ver and min_ver.lower() in ("sslv3", "ssl3.0", "tls1.0", "tls1.1", "tlsv1.0", "tlsv1.1", "1.0", "1.1"):
        findings.append({"rule_id": "ETCD-TLS-002", "severity": "HIGH", "line": _find_line(text, "tls-min-version"),
                         "message": f"Weak tls-min-version ({min_ver}); require TLS1.2 or TLS1.3."})

    ciphers = _as_str_list(cfg.get("cipher-suites"))
    if ciphers:
        weak_c = [c for c in ciphers if re.search(r"(RC4|3DES|DES|CBC_SHA(?:256|384)?$|EXPORT|NULL|^TLS_RSA_WITH_)", c, re.I)]
        if weak_c:
            findings.append({"rule_id": "ETCD-TLS-003", "severity": "HIGH", "line": _find_line(text, "cipher-suites"),
                             "message": f"Weak/non-PFS etcd cipher-suites configured: {', '.join(weak_c)}."})

    # RBAC auth-token, metrics, CORS, unsafe flags
    auth_tok = str(cfg.get("auth-token", "") or "").strip().lower()
    if auth_tok == "simple":
        findings.append({"rule_id": "ETCD-RBAC-001", "severity": "MEDIUM", "line": _find_line(text, "auth-token"),
                         "message": "auth-token: simple uses unsigned tokens; prefer signed jwt with RSA/ECDSA keys."})

    for mu in _as_str_list(cfg.get("listen-metrics-urls")):
        if mu.lower().startswith("http://") and ("0.0.0.0" in mu or "[::]" in mu):
            findings.append({"rule_id": "ETCD-NET-001", "severity": "MEDIUM", "line": _find_line(text, "listen-metrics-urls"),
                             "message": f"Metrics endpoint exposed over plaintext wildcard HTTP: {mu}."})

    if "*" in _as_str_list(cfg.get("cors")):
        findings.append({"rule_id": "ETCD-NET-001", "severity": "MEDIUM", "line": _find_line(text, "cors"),
                         "message": "Wildcard CORS ('*') configured on etcd HTTP API."})

    if _as_bool(cfg.get("unsafe-no-fsync"), False):
        findings.append({"rule_id": "ETCD-SAFETY-001", "severity": "HIGH", "line": _find_line(text, "unsafe-no-fsync"),
                         "message": "unsafe-no-fsync: true risks WAL/state corruption on crash."})

    return findings


def main(argv=None) -> int:
    return cli_main("etcd-config-yaml-security-auditor", audit_etcd_yaml, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
