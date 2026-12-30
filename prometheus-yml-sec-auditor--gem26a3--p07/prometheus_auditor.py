#!/usr/bin/env python3
"""Prometheus prometheus.yml Security & Reliability Auditor (Batch 26 P07, V3 hardened)."""
import argparse, json, re, sys
from dataclasses import dataclass, asdict
from typing import List


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str
    remediation: str


def strip_yaml_comment(line: str) -> str:
    in_q = None
    for i, ch in enumerate(line):
        if ch in ("'", '"'):
            in_q = None if in_q == ch else (ch if in_q is None else in_q)
        elif ch == "#" and in_q is None:
            return line[:i]
    return line


def parse_prom_duration_sec(val: str) -> int:
    m = re.match(r"^(\d+)(ms|s|m|h)$", val.strip().strip("'\""))
    if not m:
        return -1
    n, u = int(m.group(1)), m.group(2)
    if u == "ms":
        return max(0, n // 1000)
    return n * {"s": 1, "m": 60, "h": 3600}[u]


def audit_prometheus(text: str) -> List[Finding]:
    findings: List[Finding] = []
    section = ""
    item_scheme = "http"
    item_has_auth = False
    item_line = 0
    in_authorization = False

    def flush_item():
        nonlocal item_scheme, item_has_auth, item_line
        if item_has_auth and item_scheme == "http" and item_line > 0:
            findings.append(Finding(
                "PROM-004", "CRITICAL", item_line,
                "Authentication credentials configured over plaintext HTTP (scheme: http / http://).",
                "Switch scheme to https (or https:// URL) so credentials are not sent in cleartext."
            ))
        item_scheme = "http"
        item_has_auth = False
        item_line = 0

    for ln, raw in enumerate(text.splitlines(), 1):
        clean = strip_yaml_comment(raw).rstrip()
        if not clean.strip():
            continue
        indent = len(clean) - len(clean.lstrip(" "))
        s = clean.strip()

        if indent == 0 and s.endswith(":"):
            flush_item()
            section = s[:-1]
            in_authorization = False
            continue

        # New list item under scrape_configs / remote_write / remote_read
        if re.match(r"^-\s+", s) and section in ("scrape_configs", "remote_write", "remote_read") and indent <= 2:
            flush_item()
            item_line = ln
            in_authorization = False

        s_key = re.sub(r"^-\s+", "", s)

        if re.match(r"^authorization\s*:", s_key):
            in_authorization = True
        elif indent <= 4 and not s_key.startswith("credentials") and not s_key.startswith("type"):
            in_authorization = False

        if re.match(r"^insecure_skip_verify\s*:\s*true\b", s_key, re.I):
            findings.append(Finding(
                "PROM-001", "HIGH", ln,
                "TLS certificate verification disabled (insecure_skip_verify: true).",
                "Provide ca_file and set insecure_skip_verify: false."
            ))

        if re.match(r"^bearer_token\s*:\s*\S+", s_key) and not re.match(r"^bearer_token_file\s*:", s_key):
            item_has_auth = True
            findings.append(Finding(
                "PROM-002", "CRITICAL", ln,
                "Inline plaintext bearer_token found in prometheus.yml.",
                "Use bearer_token_file or authorization.credentials_file mounted from a secret manager."
            ))

        if re.match(r"^password\s*:\s*\S+", s_key) and not re.match(r"^password_file\s*:", s_key):
            item_has_auth = True
            findings.append(Finding(
                "PROM-003", "CRITICAL", ln,
                "Inline plaintext basic_auth password found in prometheus.yml.",
                "Replace password with password_file pointing to a 0600 secret file."
            ))

        if in_authorization and re.match(r"^credentials\s*:\s*\S+", s_key) and not re.match(r"^credentials_file\s*:", s_key):
            item_has_auth = True
            findings.append(Finding(
                "PROM-007", "CRITICAL", ln,
                "Inline plaintext authorization.credentials found in prometheus.yml.",
                "Replace credentials with credentials_file pointing to a 0600 secret file."
            ))

        if re.match(r"^(password_file|bearer_token_file|credentials_file)\s*:", s_key):
            item_has_auth = True

        m_scheme = re.match(r"^scheme\s*:\s*['\"]?(https?)['\"]?", s_key, re.I)
        if m_scheme:
            item_scheme = m_scheme.group(1).lower()

        m_url = re.match(r"^url\s*:\s*['\"]?(https?)://", s_key, re.I)
        if m_url:
            scheme_u = m_url.group(1).lower()
            item_scheme = scheme_u
            if section in ("remote_write", "remote_read") and scheme_u == "http":
                findings.append(Finding(
                    "PROM-005", "HIGH", ln,
                    f"{section} endpoint uses unencrypted http:// URL.",
                    "Use an https:// endpoint with valid TLS verification."
                ))

        m_to = re.match(r"^scrape_timeout\s*:\s*(\S+)", s_key)
        if m_to:
            sec = parse_prom_duration_sec(m_to.group(1))
            if sec > 120:
                findings.append(Finding(
                    "PROM-006", "MEDIUM", ln,
                    f"Excessive scrape_timeout ({m_to.group(1)}) risks scrape worker exhaustion.",
                    "Keep scrape_timeout below scrape_interval (typically <= 30s)."
                ))
    flush_item()
    return findings


def run_self_test() -> int:
    bad = """
scrape_configs:
  - job_name: 'api'
    scheme: http
    scrape_timeout: 5m
    bearer_token: 'super-secret-token'
    authorization:
      credentials: 'inline-auth-secret'
    tls_config:
      insecure_skip_verify: true
remote_write:
  - url: http://metrics.internal:9090/api/v1/write
    basic_auth:
      password: 'plaintext-password'
"""
    good = """
scrape_configs:
  - job_name: 'api'
    scheme: https
    scrape_timeout: 15s
    bearer_token_file: /run/secrets/prom_token
    tls_config:
      ca_file: /etc/prometheus/ca.crt
      insecure_skip_verify: false
remote_write:
  - url: https://metrics.internal:9090/api/v1/write
    basic_auth:
      password_file: /run/secrets/rw_pass
"""
    f_bad = audit_prometheus(bad)
    f_good = audit_prometheus(good)
    ids = {f.rule_id for f in f_bad}
    assert {"PROM-001", "PROM-002", "PROM-003", "PROM-004", "PROM-005", "PROM-006", "PROM-007"}.issubset(ids), f"Missing: {ids}"
    assert len(f_good) == 0, f"False positives on hardened config: {f_good}"
    print(f"[PASS] prometheus_auditor self-test passed ({len(f_bad)} findings on bad, 0 on hardened HTTPS remote_write).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Prometheus prometheus.yml Security Auditor")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.path:
        ap.error("Provide a prometheus.yml path or --self-test")
    with open(args.path, "r", encoding="utf-8") as fh:
        findings = audit_prometheus(fh.read())
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
