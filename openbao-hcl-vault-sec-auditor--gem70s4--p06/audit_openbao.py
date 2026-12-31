#!/usr/bin/env python3
"""OpenBao HCL/JSON Server Configuration Security Auditor (Batch 70 P06)."""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def strip_hcl_comments(text: str) -> str:
    """Remove #, //, and /* ... */ comments outside double-quoted strings."""
    out: List[str] = []
    i, n = 0, len(text)
    in_str = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
        elif ch == "#":
            while i < n and text[i] != "\n":
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _parse_kv_pairs(body: str) -> Dict[str, Any]:
    attrs: Dict[str, Any] = {}
    for m in re.finditer(r'([A-Za-z_][A-Za-z0-9_]*)\s*=\s*("(?:\\.|[^"\\])*"|true|false|-?\d+(?:\.\d+)?)', body):
        k, v = m.group(1), m.group(2)
        if v.startswith('"') and v.endswith('"'):
            attrs[k] = re.sub(r'\\(.)', r'\1', v[1:-1])
        elif v == "true":
            attrs[k] = True
        elif v == "false":
            attrs[k] = False
        else:
            attrs[k] = int(v) if "." not in v else float(v)
    return attrs


def parse_openbao_config(text: str) -> Dict[str, Any]:
    s = text.strip()
    if s.startswith("{"):
        data = json.loads(s)
        if not isinstance(data, dict):
            raise ValueError("JSON root must be an object")
        return data
    clean = strip_hcl_comments(text)
    cfg: Dict[str, Any] = {"listener": [], "storage": {}, "telemetry": {}}
    spans: List[tuple[int, int]] = []

    def extract_blocks(kind: str) -> List[tuple[str, Dict[str, Any]]]:
        res = []
        pat = re.compile(rf'\b{kind}\s+(?:"([^"]+)"\s*)?\{{')
        for m in pat.finditer(clean):
            label = m.group(1) or ""
            start = m.end()
            depth, j = 1, start
            in_q, esc = False, False
            while j < len(clean) and depth > 0:
                ch = clean[j]
                if in_q:
                    if esc:
                        esc = False
                    elif ch == "\\":
                        esc = True
                    elif ch == '"':
                        in_q = False
                else:
                    if ch == '"':
                        in_q = True
                    elif ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                j += 1
            body = clean[start:j - 1]
            spans.append((m.start(), j))
            res.append((label, _parse_kv_pairs(body)))
        return res

    for label, attrs in extract_blocks("listener"):
        cfg["listener"].append({label or "tcp": attrs})
    for label, attrs in extract_blocks("storage"):
        cfg["storage"][label or "default"] = attrs
    for _, attrs in extract_blocks("telemetry"):
        cfg["telemetry"].update(attrs)

    # Top-level attributes outside extracted blocks
    masked = list(clean)
    for a, b in spans:
        for k in range(a, min(b, len(masked))):
            masked[k] = " "
    top_attrs = _parse_kv_pairs("".join(masked))
    cfg.update(top_attrs)
    return cfg


def _is_truthy(v: Any) -> bool:
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return v != 0
    return str(v).strip().lower() in {"1", "true", "yes"}


def _check_http_addr(val: Any, key: str, findings: List[Dict[str, str]]) -> None:
    if not isinstance(val, str) or not val.strip():
        return
    try:
        u = urlparse(val.strip())
        host = (u.hostname or "").lower()
        if u.scheme.lower() == "http" and host not in LOCAL_HOSTS:
            findings.append({
                "rule": "BAO-005", "severity": "HIGH", "key": key,
                "message": f"{key} uses plaintext HTTP on non-local host '{host}'.",
                "remediation": f"Switch {key} to https:// with valid TLS certificates.",
            })
    except ValueError:
        findings.append({
            "rule": "BAO-005", "severity": "MEDIUM", "key": key,
            "message": f"{key} is not a valid URL: '{val}'.",
            "remediation": f"Provide a valid https:// URL for {key}.",
        })


def audit_openbao(text: str) -> List[Dict[str, str]]:
    cfg = parse_openbao_config(text)
    findings: List[Dict[str, str]] = []

    def add(rule: str, sev: str, key: str, msg: str, rem: str) -> None:
        findings.append({"rule": rule, "severity": sev, "key": key, "message": msg, "remediation": rem})

    # Listeners
    listeners = cfg.get("listener", [])
    if isinstance(listeners, dict):
        listeners = [listeners]
    for item in listeners:
        if not isinstance(item, dict):
            continue
        for ltype, lcfg in item.items():
            if not isinstance(lcfg, dict):
                continue
            if _is_truthy(lcfg.get("tls_disable", False)):
                add("BAO-001", "CRITICAL", f"listener.{ltype}.tls_disable",
                    "Listener has tls_disable enabled; secrets and tokens travel in plaintext.",
                    "Set tls_disable = false and provide tls_cert_file / tls_key_file.")
            min_ver = str(lcfg.get("tls_min_version", "")).lower()
            if min_ver in {"tls10", "tls11"}:
                add("BAO-002", "HIGH", f"listener.{ltype}.tls_min_version",
                    f"Weak TLS version '{min_ver}' allowed on listener.",
                    "Set tls_min_version = \"tls12\" or \"tls13\".")
            addr = str(lcfg.get("address", "")).strip()
            is_wild = addr.startswith("0.0.0.0") or addr.startswith("[::]") or addr == "::" or addr.startswith(":")
            if _is_truthy(cfg.get("ui", False)) and is_wild and not _is_truthy(lcfg.get("tls_require_and_verify_client_cert", False)):
                add("BAO-008", "LOW", "ui",
                    "Web UI is enabled on wildcard 0.0.0.0 without mTLS client cert enforcement.",
                    "Restrict UI access via firewall/reverse proxy or enable mTLS.")

    # Top-level flags
    if _is_truthy(cfg.get("disable_mlock", False)):
        add("BAO-003", "HIGH", "disable_mlock",
            "disable_mlock = true allows sensitive memory pages to be swapped to disk.",
            "Set disable_mlock = false and grant IPC_LOCK capability.")
    if _is_truthy(cfg.get("raw_storage_endpoint", False)):
        add("BAO-004", "CRITICAL", "raw_storage_endpoint",
            "raw_storage_endpoint = true exposes /sys/raw bypassing secret engine boundaries.",
            "Remove or set raw_storage_endpoint = false in production.")

    _check_http_addr(cfg.get("api_addr"), "api_addr", findings)
    _check_http_addr(cfg.get("cluster_addr"), "cluster_addr", findings)

    # Storage backend
    storage = cfg.get("storage", {})
    if isinstance(storage, dict):
        for stype in storage.keys():
            if stype.lower() in {"file", "inmem"}:
                add("BAO-006", "MEDIUM", f"storage.{stype}",
                    f"Storage backend '{stype}' is non-HA / unsuitable for production clustering.",
                    "Use integrated Raft storage (`storage \"raft\"`) for HA deployments.")

    # Telemetry
    tel = cfg.get("telemetry", {})
    if isinstance(tel, dict) and _is_truthy(tel.get("unauthenticated_metrics_access", False)):
        add("BAO-007", "MEDIUM", "telemetry.unauthenticated_metrics_access",
            "Prometheus /sys/metrics endpoint is exposed without authentication.",
            "Set unauthenticated_metrics_access = false and use a scoped metrics token.")

    return findings


def run_self_test() -> None:
    vuln_hcl = """
// Insecure OpenBao config
ui = true
disable_mlock = true
raw_storage_endpoint = true
api_addr = "http://bao.internal.example.com:8200"
storage "inmem" {}
listener "tcp" {
  address = "0.0.0.0:8200"
  tls_disable = 1
  tls_min_version = "tls10"
}
telemetry {
  unauthenticated_metrics_access = true
}
"""
    f1 = audit_openbao(vuln_hcl)
    rules1 = {f["rule"] for f in f1}
    expected = {"BAO-001", "BAO-002", "BAO-003", "BAO-004", "BAO-005", "BAO-006", "BAO-007", "BAO-008"}
    assert expected.issubset(rules1), f"Missing rules: {expected - rules1}"

    hard_hcl = """
ui = false
disable_mlock = false
api_addr = "https://bao.internal.example.com:8200"
cluster_addr = "https://bao.internal.example.com:8201"
storage "raft" {
  path = "/openbao/data"
  node_id = "node1"
}
listener "tcp" {
  address = "10.0.0.5:8200"
  tls_disable = false
  tls_min_version = "tls13"
  tls_cert_file = "/etc/openbao/tls.crt"
  tls_key_file = "/etc/openbao/tls.key"
}
telemetry {
  unauthenticated_metrics_access = false
}
"""
    f2 = audit_openbao(hard_hcl)
    assert len(f2) == 0, f"Expected 0 findings on hardened HCL, got {f2}"

    # JSON format test
    j = json.dumps({"disable_mlock": True, "listener": [{"tcp": {"tls_disable": True}}]})
    f3 = audit_openbao(j)
    assert {"BAO-001", "BAO-003"}.issubset({f["rule"] for f in f3})
    print(f"SELF-TEST PASS: hcl_vuln={len(f1)}, hcl_hardened=0, json_vuln={len(f3)}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit OpenBao HCL/JSON config for security risks.")
    ap.add_argument("config_file", nargs="?", help="Path to OpenBao HCL or JSON config")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    ap.add_argument("--self-test", action="store_true", help="Run built-in unit tests")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.config_file:
        ap.print_help()
        return 1
    try:
        findings = audit_openbao(Path(args.config_file).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, json.JSONDecodeError) as exc:
        print(f"Error auditing {args.config_file}: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} ({f['key']}): {f['message']}")
        if not findings:
            print("OK: No OpenBao security issues detected.")
    return 2 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
