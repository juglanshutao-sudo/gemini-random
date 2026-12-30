#!/usr/bin/env python3
"""Qdrant config.yaml Security Auditor (PyYAML with stdlib indentation-aware fallback)."""
from __future__ import annotations
import argparse
import ipaddress
import json
import sys
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except Exception:
    yaml = None

WEAK_KEYS = {"", "changeme", "secret", "password", "qdrant", "apikey", "test", "123456"}


def _parse_scalar(val: str) -> Any:
    s = val.strip()
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        return s[1:-1]
    low = s.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in {"null", "~", ""}:
        return None
    try:
        return int(s)
    except ValueError:
        return s


def _strip_comment(line: str) -> str:
    in_dq = False
    in_sq = False
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "\\" and in_dq:
            i += 2
            continue
        if ch == '"' and not in_sq:
            in_dq = not in_dq
        elif ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == "#" and not in_dq and not in_sq and (i == 0 or line[i - 1].isspace()):
            return line[:i]
        i += 1
    return line


def parse_yaml_minimal(raw: str) -> dict[str, Any]:
    if yaml is not None:
        doc = yaml.safe_load(raw)
        return doc if isinstance(doc, dict) else {}
    root: dict[str, Any] = {}
    stack: list[tuple[int, dict[str, Any]]] = [(-1, root)]
    for raw_line in raw.splitlines():
        line = _strip_comment(raw_line).rstrip()
        if not line.strip() or line.strip().startswith("- "):
            continue
        indent = len(line) - len(line.lstrip(" "))
        if ":" not in line:
            continue
        k, v = line.strip().split(":", 1)
        k = k.strip().strip('"').strip("'")
        v = v.strip()
        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        if not v:
            child: dict[str, Any] = {}
            parent[k] = child
            stack.append((indent, child))
        else:
            parent[k] = _parse_scalar(v)
    return root


def _finding(rule_id: str, severity: str, path: str, message: str, remediation: str) -> dict[str, str]:
    return {
        "rule_id": rule_id,
        "severity": severity,
        "path": path,
        "message": message,
        "remediation": remediation,
    }


def audit_yaml(raw: str) -> dict[str, Any]:
    data = parse_yaml_minimal(raw)
    findings: list[dict[str, str]] = []

    svc = data.get("service") if isinstance(data.get("service"), dict) else {}
    tls = data.get("tls") if isinstance(data.get("tls"), dict) else {}
    cluster = data.get("cluster") if isinstance(data.get("cluster"), dict) else {}
    p2p = cluster.get("p2p") if isinstance(cluster.get("p2p"), dict) else {}

    api_key = str(svc.get("api_key") or "").strip()
    if not api_key:
        findings.append(_finding(
            "QD-001", "CRITICAL", "service.api_key",
            "service.api_key is missing or empty; Qdrant REST/gRPC endpoints are unauthenticated.",
            "Set a strong >= 32-char API key via QDRANT__SERVICE__API_KEY environment variable.",
        ))
    elif not (api_key.startswith("${") and api_key.endswith("}")):
        if len(api_key) < 16 or api_key.lower() in WEAK_KEYS:
            findings.append(_finding(
                "QD-001", "CRITICAL", "service.api_key",
                "service.api_key is shorter than 16 characters or matches a weak placeholder.",
                "Use a high-entropy 32+ character key injected from a secrets manager.",
            ))

    host = str(svc.get("host", "0.0.0.0")).strip()
    enable_tls = svc.get("enable_tls") is True
    is_lb = host.lower() in {"localhost", "127.0.0.1", "::1"}
    if not is_lb:
        try:
            is_lb = ipaddress.ip_address(host).is_loopback
        except ValueError:
            is_lb = False
    if not is_lb and not enable_tls:
        findings.append(_finding(
            "QD-002", "CRITICAL", "service.enable_tls",
            f"Qdrant binds '{host}' with service.enable_tls disabled.",
            "Enable service.enable_tls: true with valid cert/key or bind host to 127.0.0.1 behind a TLS proxy.",
        ))

    ro_key = str(svc.get("read_only_api_key") or "").strip()
    if api_key and ro_key and ro_key == api_key:
        findings.append(_finding(
            "QD-003", "HIGH", "service.read_only_api_key",
            "read_only_api_key is identical to admin api_key (no least-privilege separation).",
            "Generate a distinct read_only_api_key for search-only clients.",
        ))
    if svc.get("enable_cors") is True and host in {"0.0.0.0", "::"}:
        findings.append(_finding(
            "QD-003", "HIGH", "service.enable_cors",
            "service.enable_cors is true on a wildcard-bound instance.",
            "Disable service.enable_cors unless browser clients require direct access.",
        ))

    if cluster.get("enabled") is True and p2p.get("enable_tls") is not True:
        findings.append(_finding(
            "QD-004", "HIGH", "cluster.p2p.enable_tls",
            "Cluster mode is enabled without cluster.p2p.enable_tls: true.",
            "Enable cluster.p2p.enable_tls: true to encrypt inter-node Raft and vector replication traffic.",
        ))

    if enable_tls and (not tls.get("cert") or not tls.get("key")):
        findings.append(_finding(
            "QD-005", "HIGH", "tls.cert/tls.key",
            "service.enable_tls is true but tls.cert or tls.key is missing.",
            "Provide both tls.cert and tls.key paths.",
        ))

    if str(data.get("log_level", "INFO")).upper() in {"DEBUG", "TRACE"}:
        findings.append(_finding(
            "QD-006", "MEDIUM", "log_level",
            f"log_level is {data.get('log_level')}, risking payload leakage.",
            "Set log_level: INFO or WARN in production.",
        ))
    if data.get("telemetry_disabled") is not True:
        findings.append(_finding(
            "QD-006", "MEDIUM", "telemetry_disabled",
            "telemetry_disabled is false or omitted.",
            "Set telemetry_disabled: true in restricted or compliance-scoped deployments.",
        ))

    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - counts["CRITICAL"] * 25 - counts["HIGH"] * 12 - counts["MEDIUM"] * 6 - counts["LOW"] * 2)
    return {"score": score, "counts": counts, "findings": findings}


VULN_YAML = """log_level: DEBUG
telemetry_disabled: false
service:
  host: 0.0.0.0
  enable_tls: false
  enable_cors: true
  api_key: secret
  read_only_api_key: secret
cluster:
  enabled: true
  p2p:
    enable_tls: false
"""

HARDENED_YAML = """log_level: INFO
telemetry_disabled: true
service:
  host: 127.0.0.1
  enable_tls: true
  enable_cors: false
  api_key: "${QDRANT_ADMIN_KEY}"
  read_only_api_key: "${QDRANT_RO_KEY}"
tls:
  cert: /etc/qdrant/cert.pem
  key: /etc/qdrant/key.pem
cluster:
  enabled: true
  p2p:
    enable_tls: true
"""


def run_self_test() -> None:
    r_v = audit_yaml(VULN_YAML)
    assert r_v["counts"]["CRITICAL"] == 2, r_v
    assert r_v["counts"]["HIGH"] == 3, r_v
    assert r_v["counts"]["MEDIUM"] == 2, r_v

    r_h = audit_yaml(HARDENED_YAML)
    assert len(r_h["findings"]) == 0, r_h
    assert r_h["score"] == 100, r_h
    print("[PASS] Qdrant config.yaml auditor self-test (2/2 assertions)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Audit Qdrant config.yaml for security misconfigurations.")
    ap.add_argument("config", nargs="?", help="Path to config.yaml")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.config:
        ap.error("Provide path to config.yaml or --self-test")
    res = audit_yaml(Path(args.config).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Qdrant Security Score: {res['score']}/100 | Counts: {res['counts']}")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['path']}): {f['message']}")
    sys.exit(1 if res["counts"]["CRITICAL"] > 0 else 0)


if __name__ == "__main__":
    main()
