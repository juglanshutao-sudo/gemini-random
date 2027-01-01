#!/usr/bin/env python3
"""Pomerium Zero-Trust Proxy config.yaml / .env Security Auditor (Batch 99 P05)."""
import argparse
import base64
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

WEAK_SECRETS = {"changeme", "secret", "password", "example", "test", "default", "replace_me", "your_secret"}

ENV_PLACEHOLDER_RE = re.compile(r"^\$\{[A-Za-z_][A-Za-z0-9_]*(:-[^}]*)?\}$|^\$[A-Za-z_][A-Za-z0-9_]*$")

def strip_comment(line: str) -> str:
    in_sq = in_dq = False
    escaped = False
    for i, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and (in_sq or in_dq):
            escaped = True
            continue
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
        elif ch == "#" and not in_sq and not in_dq:
            return line[:i]
    return line

def unquote(val: str) -> str:
    v = val.strip()
    if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
        return v[1:-1]
    return v

def is_local_host(url_str: str) -> bool:
    try:
        p = urlparse(url_str)
        host = (p.hostname or "").lower()
        return host in {"localhost", "127.0.0.1", "::1"}
    except ValueError:
        return False

def secret_decoded_len(val: str) -> int:
    v = val.strip()
    if not v:
        return 0
    if ENV_PLACEHOLDER_RE.match(v):
        return 32  # Env var reference assumed externally injected
    try:
        raw = base64.b64decode(v, validate=True)
        return len(raw)
    except Exception:
        return len(v.encode("utf-8"))

def parse_kv_lines(text: str):
    """Lightweight quote/comment-safe extractor for Pomerium YAML and .env files."""
    entries = []
    routes = []
    cur_route = None
    in_routes = False
    for lineno, raw in enumerate(text.splitlines(), 1):
        cleaned = strip_comment(raw).rstrip()
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        s = cleaned.strip()
        if re.match(r"^routes\s*:", s):
            in_routes = True
            cur_route = None
            continue
        if in_routes:
            if indent == 0 and not s.startswith("-"):
                in_routes = False
            elif s.startswith("- "):
                cur_route = {"_line": lineno}
                routes.append(cur_route)
                rest = s[2:].strip()
                if ":" in rest:
                    k, v = rest.split(":", 1)
                    cur_route[k.strip().lower()] = unquote(v)
                continue
            elif cur_route is not None and ":" in s:
                k, v = s.split(":", 1)
                cur_route[k.strip().lower()] = unquote(v)
                continue
        # Top-level YAML key: value or .env KEY=VALUE
        if "=" in s and (":" not in s or s.index("=") < s.index(":")):
            k, v = s.split("=", 1)
            entries.append((lineno, k.strip().lower(), unquote(v)))
        elif ":" in s:
            k, v = s.split(":", 1)
            entries.append((lineno, k.strip().lower(), unquote(v)))
    return entries, routes

def audit_text(text: str):
    findings = []
    entries, routes = parse_kv_lines(text)
    kv = {k: (lineno, v) for lineno, k, v in entries}

    def add(rule_id, severity, line, message, remediation):
        findings.append({
            "rule_id": rule_id,
            "severity": severity,
            "line": line,
            "message": message,
            "remediation": remediation,
        })

    # POM-001: shared_secret and cookie_secret strength
    for key in ("shared_secret", "cookie_secret"):
        if key not in kv:
            add("POM-001", "CRITICAL", 1, f"Missing required cryptographic key `{key}`.",
                f"Generate a 32-byte random Base64 key (`head -c32 /dev/urandom | base64`) and inject `{key}` via secrets manager.")
        else:
            ln, val = kv[key]
            low = val.lower()
            if any(w in low for w in WEAK_SECRETS) or secret_decoded_len(val) < 32:
                add("POM-001", "CRITICAL", ln, f"Weak or undersized `{key}` (must be >= 32 decoded bytes, non-placeholder).",
                    f"Replace `{key}` with a freshly generated 256-bit Base64 secret.")

    # POM-002: insecure_server or plaintext authenticate_service_url
    if "insecure_server" in kv and kv["insecure_server"][1].lower() == "true":
        add("POM-002", "CRITICAL", kv["insecure_server"][0],
            "`insecure_server: true` disables TLS termination on Pomerium ingress.",
            "Set `insecure_server: false` and configure TLS certificates or `autocert: true`.")
    if "authenticate_service_url" in kv:
        ln, url = kv["authenticate_service_url"]
        if url.lower().startswith("http://") and not is_local_host(url):
            add("POM-002", "CRITICAL", ln,
                f"`authenticate_service_url` uses plaintext HTTP (`{url}`) on a non-localhost domain.",
                "Use `https://` for `authenticate_service_url` in production.")

    # POM-003 & POM-004: Route-level overbroad access and tls_skip_verify
    for rt in routes:
        ln = rt.get("_line", 1)
        frm = rt.get("from", "<unknown>")
        if rt.get("allow_public_unauthenticated_access", "").lower() == "true":
            add("POM-003", "HIGH", ln,
                f"Route `{frm}` enables `allow_public_unauthenticated_access: true`, bypassing zero-trust authentication.",
                "Remove `allow_public_unauthenticated_access` or restrict to explicit public health endpoints with strict path scoping.")
        if rt.get("allow_any_authenticated_user", "").lower() == "true":
            if any(tok in frm.lower() for tok in ("admin", "internal", "ops", "db", "vault", "api")):
                add("POM-003", "HIGH", ln,
                    f"Sensitive route `{frm}` allows any authenticated user (`allow_any_authenticated_user: true`).",
                    "Enforce explicit `allowed_groups`, `allowed_users`, or PPL `policy` rules.")
        if rt.get("tls_skip_verify", "").lower() == "true":
            add("POM-004", "HIGH", ln,
                f"Route `{frm}` sets `tls_skip_verify: true`, disabling upstream TLS certificate verification.",
                "Pin the upstream CA via `tls_custom_ca` or `tls_custom_ca_file` and set `tls_skip_verify: false`.")

    # POM-005: Cookie flags
    if "cookie_secure" in kv and kv["cookie_secure"][1].lower() == "false":
        add("POM-005", "HIGH", kv["cookie_secure"][0],
            "`cookie_secure: false` allows session cookies over unencrypted HTTP.",
            "Set `cookie_secure: true`.")
    if "cookie_http_only" in kv and kv["cookie_http_only"][1].lower() == "false":
        add("POM-005", "HIGH", kv["cookie_http_only"][0],
            "`cookie_http_only: false` exposes session cookies to JavaScript (XSS session theft).",
            "Set `cookie_http_only: true`.")
    if "cookie_same_site" in kv and kv["cookie_same_site"][1].lower() == "none":
        if kv.get("cookie_secure", (0, ""))[1].lower() != "true":
            add("POM-005", "HIGH", kv["cookie_same_site"][0],
                "`cookie_same_site: none` requires explicit `cookie_secure: true` to prevent insecure/rejected cookies.",
                "Use `cookie_same_site: lax` or explicitly set `cookie_secure: true`.")

    # POM-006: Public metrics_address exposure
    if "metrics_address" in kv:
        ln, addr = kv["metrics_address"]
        if addr.startswith("0.0.0.0:") or addr.startswith("[::]:") or addr.startswith(":::") or addr.startswith(":"):
            add("POM-006", "MEDIUM", ln,
                f"`metrics_address: {addr}` binds Prometheus metrics on all network interfaces.",
                "Bind `metrics_address` to `127.0.0.1:9090` or an internal management interface.")

    return findings

def run_self_test():
    insecure = """
# Insecure Pomerium test config
shared_secret: changeme
cookie_secret: short
insecure_server: true
authenticate_service_url: http://auth.corp.example.com
cookie_secure: false
cookie_http_only: false
metrics_address: 0.0.0.0:9090
routes:
  - from: https://admin.corp.example.com
    to: https://10.0.0.5:8443
    allow_any_authenticated_user: true
    tls_skip_verify: true
  - from: https://internal.corp.example.com
    to: https://10.0.0.6:8443
    allow_public_unauthenticated_access: true
"""
    f_bad = audit_text(insecure)
    ids = {f["rule_id"] for f in f_bad}
    assert {"POM-001", "POM-002", "POM-003", "POM-004", "POM-005", "POM-006"}.issubset(ids), f"Missing rules: {ids}"

    good_secret = base64.b64encode(b"0123456789abcdef0123456789abcdef").decode()
    secure = f"""
shared_secret: "{good_secret}"
cookie_secret: "{good_secret}"
insecure_server: false
authenticate_service_url: https://auth.corp.example.com
cookie_secure: true
cookie_http_only: true
metrics_address: 127.0.0.1:9090
routes:
  - from: https://admin.corp.example.com
    to: https://10.0.0.5:8443
    tls_skip_verify: false # safe comment with allow_public_unauthenticated_access: true
"""
    f_good = audit_text(secure)
    assert len(f_good) == 0, f"Expected 0 findings on hardened config, got: {f_good}"
    print(f"POMERIUM_SELF_TEST_PASS: insecure_findings={len(f_bad)}, secure_findings={len(f_good)}")

def main():
    ap = argparse.ArgumentParser(description="Pomerium Zero-Trust Proxy Security Auditor")
    ap.add_argument("path", nargs="?", help="Path to Pomerium config.yaml or .env")
    ap.add_argument("--json", action="store_true", help="Output findings as JSON")
    ap.add_argument("--fail-on", choices=["CRITICAL", "HIGH", "MEDIUM"], default="HIGH")
    ap.add_argument("--self-test", action="store_true", help="Run built-in unit self-test")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.path:
        ap.error("Provide a config file path or --self-test")
    text = Path(args.path).read_text(encoding="utf-8")
    findings = audit_text(text)
    if args.json:
        print(json.dumps({"file": args.path, "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")
        if not findings:
            print("PASS: 0 security findings.")
    order = {"MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}
    thresh = order[args.fail_on]
    return 1 if any(order[f["severity"]] >= thresh for f in findings) else 0

if __name__ == "__main__":
    sys.exit(main())
