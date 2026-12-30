#!/usr/bin/env python3
"""Envoy Proxy Configuration Security Linter (V3).

Checks 6 Envoy security hardening rules (YAML & JSON):
- ENV-001: Admin interface bound to non-loopback address (0.0.0.0, ::, or non-127.0.0.1/::1)
- ENV-002: Weak TLS minimum_protocol_version (TLSv1_0 / TLSv1_1)
- ENV-003: Listener missing transport_socket TLS configuration (per-listener scoped)
- ENV-004: Permissive CORS allow_origin_string_match ('*', 'http://...', or safe_regex '.*')
- ENV-005: HTTP connection manager missing use_remote_address: true or xff_num_trusted_hops
- ENV-006: Cluster missing TLS validation (trusted_ca absent when TLS enabled)
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def strip_yaml_comment(raw: str, is_json: bool) -> str:
    if is_json:
        return raw.strip()
    out = []
    in_q = None
    for i, ch in enumerate(raw):
        if in_q:
            out.append(ch)
            if ch == in_q:
                in_q = None
        else:
            if ch in ('"', "'"):
                in_q = ch
                out.append(ch)
            elif ch == "#" and (i == 0 or raw[i - 1].isspace()):
                break
            else:
                out.append(ch)
    return "".join(out)


def lint_envoy(text: str) -> list[dict]:
    findings: list[dict] = []
    stripped_whole = text.lstrip()
    is_json = stripped_whole.startswith("{")

    in_admin = False
    in_cors = False
    in_listeners = False
    in_clusters = False
    has_hcm = False
    has_remote_guard = False

    listeners: list[dict] = []
    cur_listener: dict | None = None
    clusters: list[dict] = []
    cur_cluster: dict | None = None

    for lineno, raw in enumerate(text.splitlines(), 1):
        clean_raw = strip_yaml_comment(raw, is_json)
        line = clean_raw.strip()
        if not line:
            continue
        indent = len(clean_raw) - len(clean_raw.lstrip(" "))
        cl = line.lower()

        if not is_json and indent == 0 and ":" in cl:
            in_admin = cl.startswith("admin:")
            if not in_admin:
                in_listeners = False
                in_clusters = False
                in_cors = False
        elif is_json:
            if re.search(r'"admin"\s*:', cl):
                in_admin = True
            elif re.search(r'"(static_resources|dynamic_resources|layered_runtime|node)"\s*:', cl):
                in_admin = False

        if re.search(r'\b"?listeners"?\s*:', cl):
            in_listeners, in_clusters = True, False
        if re.search(r'\b"?clusters"?\s*:', cl):
            in_clusters, in_listeners = True, False
        if re.search(r'\b"?(cors|allow_origin_string_match)"?\s*:', cl):
            in_cors = True
        elif re.search(r'\b"?(routes|clusters|filter_chains|http_filters)"?\s*:', cl) and "cors" not in cl:
            in_cors = False

        if in_listeners and re.match(r'^-\s+name\s*:', cl):
            cur_listener = {"line": lineno, "has_tls": False}
            listeners.append(cur_listener)
        if in_clusters and re.match(r'^-\s+name\s*:', cl):
            cur_cluster = {"line": lineno, "has_tls": False, "has_ca": False}
            clusters.append(cur_cluster)

        if in_admin:
            m_addr = re.search(r'"?address"?\s*:\s*["\']?([0-9a-fA-F:\.]+)["\']?', cl)
            if m_addr and m_addr.group(1) not in ("127.0.0.1", "::1", "localhost"):
                findings.append({
                    "rule": "ENV-001", "severity": "CRITICAL", "line": lineno,
                    "message": f"Envoy admin interface bound to non-loopback address '{m_addr.group(1)}'.",
                })

        if re.search(r'tls_minimum_protocol_version"?\s*:\s*["\']?(tlsv1_0|tlsv1_1)["\']?', cl):
            findings.append({
                "rule": "ENV-002", "severity": "HIGH", "line": lineno,
                "message": "Weak TLS minimum protocol version (TLSv1_0/TLSv1_1); require TLSv1_2 or TLSv1_3.",
            })

        if in_cors and (
            re.search(r'"?(exact|prefix)"?\s*:\s*["\'](\*|http://[^"\']*)["\']', cl)
            or re.search(r'"?regex"?\s*:\s*["\']\.\*["\']', cl)
        ):
            findings.append({
                "rule": "ENV-004", "severity": "HIGH", "line": lineno,
                "message": "Overly permissive CORS origin match ('*', 'http://', or '.*') detected.",
            })

        if "envoy.filters.network.http_connection_manager" in cl:
            has_hcm = True
        if re.search(r'use_remote_address"?\s*:\s*true', cl) or re.search(r'xff_num_trusted_hops"?\s*:\s*[1-9]\d*', cl):
            has_remote_guard = True

        if "transport_socket" in cl or "downstream_tls_context" in cl:
            if cur_listener is not None:
                cur_listener["has_tls"] = True
        if "upstream_tls_context" in cl:
            if cur_cluster is not None:
                cur_cluster["has_tls"] = True
        if "trusted_ca" in cl:
            if cur_cluster is not None:
                cur_cluster["has_ca"] = True

    for lst in listeners:
        if not lst["has_tls"]:
            findings.append({
                "rule": "ENV-003", "severity": "HIGH", "line": lst["line"],
                "message": "Listener lacks TLS transport_socket / downstream_tls_context.",
            })
    if has_hcm and not has_remote_guard:
        findings.append({
            "rule": "ENV-005", "severity": "MEDIUM", "line": 1,
            "message": "HTTP connection manager missing 'use_remote_address: true' or 'xff_num_trusted_hops'.",
        })
    for clu in clusters:
        if clu["has_tls"] and not clu["has_ca"]:
            findings.append({
                "rule": "ENV-006", "severity": "HIGH", "line": clu["line"],
                "message": "Upstream TLS context missing 'trusted_ca' validation_context.",
            })

    return sorted(findings, key=lambda x: (x["line"], x["rule"]))


def self_test() -> int:
    bad_yaml = """
admin:
  address:
    socket_address: { address: 0.0.0.0, port_value: 9901 }
static_resources:
  listeners:
  - name: http_listener
    filter_chains:
    - filters:
      - name: envoy.filters.network.http_connection_manager
        typed_config:
          cors:
            allow_origin_string_match:
            - prefix: "http://evil.com"
          tls_minimum_protocol_version: TLSv1_0
  clusters:
  - name: backend
    transport_socket:
      typed_config:
        upstream_tls_context: {}
"""
    good_yaml = """
admin:
  address:
    socket_address: { address: 127.0.0.1, port_value: 9901 }
dynamic_resources:
  cds_config: {}
static_resources:
  listeners:
  - name: https_listener
    filter_chains:
    - transport_socket:
        name: envoy.transport_sockets.tls
        typed_config:
          tls_minimum_protocol_version: TLSv1_3
      filters:
      - name: envoy.filters.network.http_connection_manager
        typed_config:
          xff_num_trusted_hops: 2
          routes:
          - match:
              exact: "*"
  clusters:
  - name: backend
    transport_socket:
      typed_config:
        upstream_tls_context:
          common_tls_context:
            validation_context:
              trusted_ca: { filename: /etc/ssl/certs/ca.pem }
"""
    bad_rules = {f["rule"] for f in lint_envoy(bad_yaml)}
    expected = {"ENV-001", "ENV-002", "ENV-003", "ENV-004", "ENV-005", "ENV-006"}
    assert bad_rules == expected, f"Expected {expected}, got {bad_rules}"
    good_findings = lint_envoy(good_yaml)
    assert good_findings == [], f"Expected 0 findings on hardened Envoy config, got {good_findings}"
    print("envoy_sec_lint self-test: 2/2 PASS (all 6 rules + CORS scoping + xff_num_trusted_hops verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Envoy Proxy configuration security linter")
    ap.add_argument("file", nargs="?", help="Path to envoy.yaml or envoy.json")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.file:
        ap.print_help()
        return 2
    findings = lint_envoy(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps({"file": args.file, "findings_count": len(findings), "findings": findings}, indent=2))
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
