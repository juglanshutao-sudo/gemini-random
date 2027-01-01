#!/usr/bin/env python3
"""Ory Kratos Auth Server kratos.yaml Security Auditor (Batch 99 P07)."""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

WEAK_TOKENS = ("please-change", "changeme", "32-long-secret", "secret", "default", "example", "test")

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

def is_local(url_str: str) -> bool:
    try:
        p = urlparse(url_str)
        return (p.hostname or "").lower() in {"localhost", "127.0.0.1", "::1"}
    except ValueError:
        return False

def parse_flat_yaml(text: str):
    """Flatten nested YAML keys (dotted paths) and list items with line numbers."""
    flat = []
    stack = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        cleaned = strip_comment(raw).rstrip()
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        s = cleaned.strip()
        while stack and stack[-1][0] >= indent:
            stack.pop()
        if s.startswith("- "):
            val = unquote(s[2:].strip())
            path = ".".join(x[1] for x in stack)
            flat.append((lineno, path + "[]", val))
            continue
        if ":" in s:
            k, v = s.split(":", 1)
            k = k.strip().lower()
            v = v.strip()
            path = ".".join([x[1] for x in stack] + [k])
            if v:
                if v.startswith("[") and v.endswith("]"):
                    inner = v[1:-1].strip()
                    if inner:
                        for elem in inner.split(","):
                            el = unquote(elem.strip())
                            if el:
                                flat.append((lineno, path + "[]", el))
                else:
                    flat.append((lineno, path, unquote(v)))
            else:
                stack.append((indent, k))
    return flat

def audit_text(text: str):
    findings = []
    flat = parse_flat_yaml(text)
    by_key = {}
    for ln, k, v in flat:
        by_key.setdefault(k, []).append((ln, v))

    def add(rule_id, severity, line, message, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "line": line,
            "message": message, "remediation": remediation,
        })

    # KRA-001: secrets.cookie and secrets.cipher
    for sec_key, exact_len in (("secrets.cookie[]", None), ("secrets.cipher[]", 32)):
        vals = by_key.get(sec_key, [])
        if not vals:
            add("KRA-001", "CRITICAL", 1, f"Missing `{sec_key[:-2]}` cryptographic secret list.",
                f"Provide cryptographically random secrets in `{sec_key[:-2]}` via environment variables or secret manager.")
        for ln, v in vals:
            if v.startswith("${"):
                continue
            low = v.lower()
            if any(w in low for w in WEAK_TOKENS) or len(v) < 16:
                add("KRA-001", "CRITICAL", ln, f"Weak/placeholder secret in `{sec_key[:-2]}`.",
                    "Rotate to a high-entropy random secret.")
            elif exact_len and len(v.encode("utf-8")) != exact_len:
                add("KRA-001", "CRITICAL", ln, f"`secrets.cipher` entry length is {len(v.encode('utf-8'))} bytes (AES-256 requires exactly 32 bytes).",
                    "Provide an exact 32-byte random cipher secret.")

    # KRA-002: Admin API exposed on 0.0.0.0 or HTTP public base_url
    for ln, v in by_key.get("serve.admin.host", []):
        if v in {"0.0.0.0", "::", "[::]"}:
            add("KRA-002", "CRITICAL", ln,
                "`serve.admin.host` binds to all interfaces (`0.0.0.0`), risking unauthenticated Admin API exposure.",
                "Bind `serve.admin.host` to `127.0.0.1` or an isolated internal network interface.")
    for ln, v in by_key.get("serve.public.base_url", []):
        if v.lower().startswith("http://") and not is_local(v):
            add("KRA-002", "CRITICAL", ln,
                f"`serve.public.base_url` uses plaintext HTTP (`{v}`) on a non-localhost domain.",
                "Serve Ory Kratos public endpoints strictly over HTTPS.")

    # KRA-003: Cookie SameSite=None without Secure or dev mode
    ss = by_key.get("cookies.same_site", [])
    sec = by_key.get("cookies.secure", [])
    if ss and ss[0][1].lower() == "none" and (not sec or sec[0][1].lower() != "true"):
        add("KRA-003", "HIGH", ss[0][0],
            "`cookies.same_site: None` without explicit `cookies.secure: true` weakens CSRF/cookie protection.",
            "Explicitly set `cookies.secure: true` and prefer `SameSite: Lax`.")
    for ln, v in by_key.get("dev", []):
        if v.lower() == "true":
            add("KRA-003", "HIGH", ln, "`dev: true` disables production TLS and cookie security checks.",
                "Disable dev mode in production deployments.")

    # KRA-004: Password policy & Argon2 memory floor
    for ln, v in by_key.get("selfservice.methods.password.config.haveibeenpwned_enabled", []):
        if v.lower() == "false":
            add("KRA-004", "HIGH", ln,
                "`haveibeenpwned_enabled: false` disables breached-password checks.",
                "Set `haveibeenpwned_enabled: true` to block known compromised passwords.")
    for ln, v in by_key.get("selfservice.methods.password.config.min_password_length", []):
        if v.isdigit() and int(v) < 8:
            add("KRA-004", "HIGH", ln,
                f"`min_password_length: {v}` is below NIST SP 800-63B minimum (8 characters).",
                "Raise `min_password_length` to at least 12.")
    for ln, v in by_key.get("hashers.argon2.memory", []):
        m = re.match(r"^(\d+)\s*(kb|kib|mb|mib)?$", v.lower())
        if m:
            num, unit = int(m.group(1)), m.group(2) or "kb"
            kib = num * 1024 if unit in ("mb", "mib") else num
            if kib < 16384:
                add("KRA-004", "HIGH", ln,
                    f"`hashers.argon2.memory` ({v}) is below 16 MiB (OWASP minimum recommendation).",
                    "Increase `hashers.argon2.memory` to at least `64MB` (65536 KiB).")

    # KRA-005: Plaintext DB credentials or sslmode=disable in DSN
    for ln, v in by_key.get("dsn", []):
        if "sslmode=disable" in v.lower() and not is_local(v):
            add("KRA-005", "HIGH", ln,
                "`dsn` disables TLS (`sslmode=disable`) for a non-localhost database.",
                "Use `sslmode=verify-full` or `sslmode=require`.")
        try:
            p = urlparse(v)
            if p.password and not p.password.startswith("${"):
                add("KRA-005", "HIGH", ln,
                    "`dsn` embeds a plaintext database password in YAML.",
                    "Inject `DSN` via environment variable or secret store.")
        except ValueError:
            add("KRA-005", "MEDIUM", ln,
                "`dsn` URI could not be parsed; verify database connection string format and TLS settings.",
                "Use a valid DSN URI injected via secret store with `sslmode=verify-full`.")

    # KRA-006: SMTP skip_ssl_verify or wildcard CORS with credentials
    for ln, v in by_key.get("courier.smtp.connection_uri", []):
        if "skip_ssl_verify=true" in v.lower():
            add("KRA-006", "MEDIUM", ln,
                "`courier.smtp.connection_uri` sets `skip_ssl_verify=true`.",
                "Remove `skip_ssl_verify=true` and verify SMTP server certificates.")
        if v.lower().startswith("smtp://") and not is_local(v):
            add("KRA-006", "MEDIUM", ln,
                "`courier.smtp.connection_uri` uses plaintext `smtp://` to a non-localhost server.",
                "Use `smtps://` (TLS) for non-localhost SMTP servers.")
    origins = [v for _, v in by_key.get("serve.public.cors.allowed_origins[]", [])]
    allow_creds = any(v.lower() == "true" for _, v in by_key.get("serve.public.cors.allow_credentials", []))
    if "*" in origins and allow_creds:
        ln = by_key["serve.public.cors.allowed_origins[]"][0][0]
        add("KRA-006", "MEDIUM", ln,
            "Wildcard CORS origin `*` combined with `allow_credentials: true`.",
            "Explicitly enumerate trusted origins instead of `*`.")

    return findings

def run_self_test():
    insecure = """
dsn: postgres://kratos:SuperPlainPass@db.internal.example.com:5432/kratos?sslmode=disable
dev: true
serve:
  public:
    base_url: http://auth.example.com/
    cors:
      allow_credentials: true
      allowed_origins:
        - "*"
  admin:
    host: 0.0.0.0
cookies:
  same_site: None
  secure: false
secrets:
  cookie:
    - PLEASE-CHANGE-ME-I-AM-VERY-INSECURE
  cipher:
    - short-cipher-key
selfservice:
  methods:
    password:
      config:
        haveibeenpwned_enabled: false
        min_password_length: 6
hashers:
  argon2:
    memory: 4096KB
courier:
  smtp:
    connection_uri: smtps://mail.example.com:465/?skip_ssl_verify=true
"""
    f_bad = audit_text(insecure)
    ids = {f["rule_id"] for f in f_bad}
    assert {"KRA-001", "KRA-002", "KRA-003", "KRA-004", "KRA-005", "KRA-006"}.issubset(ids), f"Missing: {ids}"

    secure = """
dsn: postgres://kratos@db.internal.example.com:5432/kratos?sslmode=verify-full
serve:
  public:
    base_url: https://auth.example.com/
    cors:
      allow_credentials: true
      allowed_origins:
        - https://app.example.com
  admin:
    host: 127.0.0.1
cookies:
  same_site: Lax
  secure: true
secrets:
  cookie:
    - "${KRATOS_COOKIE_SECRET}"
  cipher:
    - "${KRATOS_CIPHER_SECRET}"
selfservice:
  methods:
    password:
      config:
        haveibeenpwned_enabled: true
        min_password_length: 12
hashers:
  argon2:
    memory: 64MB
courier:
  smtp:
    connection_uri: smtps://mail.example.com:465/
"""
    f_good = audit_text(secure)
    assert len(f_good) == 0, f"Expected 0 findings, got: {f_good}"
    print(f"KRATOS_SELF_TEST_PASS: insecure_findings={len(f_bad)}, secure_findings={len(f_good)}")

def main():
    ap = argparse.ArgumentParser(description="Ory Kratos kratos.yaml Security Auditor")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fail-on", choices=["CRITICAL", "HIGH", "MEDIUM"], default="HIGH")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.path:
        ap.error("Provide a kratos.yaml path or --self-test")
    findings = audit_text(Path(args.path).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"file": args.path, "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")
        if not findings:
            print("PASS: 0 security findings.")
    order = {"MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}
    return 1 if any(order[f["severity"]] >= order[args.fail_on] for f in findings) else 0

if __name__ == "__main__":
    sys.exit(main())
