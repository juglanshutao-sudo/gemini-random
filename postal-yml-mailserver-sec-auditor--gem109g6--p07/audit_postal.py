#!/usr/bin/env python3
"""Offline security auditor for Postal mail server postal.yml configuration."""
import argparse
import json
import re
import sys

WEAK_SECRETS = {"", "changeme", "secret", "password", "postal", "default", "replace_me", "123456"}
LOOPBACK = {"localhost", "127.0.0.1", "::1"}


def _clean_yaml_val(raw: str) -> str:
    raw = raw.strip()
    if not raw:
        return ""
    if raw[0] == '"':
        out, i, escaped = [], 1, False
        while i < len(raw):
            ch = raw[i]
            if escaped:
                out.append(ch)
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                return "".join(out)
            else:
                out.append(ch)
            i += 1
        return "".join(out)
    if raw[0] == "'":
        out, i = [], 1
        while i < len(raw):
            if raw[i] == "'":
                if i + 1 < len(raw) and raw[i + 1] == "'":
                    out.append("'")
                    i += 2
                    continue
                return "".join(out)
            out.append(raw[i])
            i += 1
        return "".join(out)
    m = re.search(r"\s+#", raw)
    return (raw[: m.start()] if m else raw).strip()


def parse_nested_yaml(text: str) -> dict:
    """Minimal indentation-aware YAML subset parser returning dotted key paths."""
    flat = {}
    stack = []
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        norm = raw.replace("\t", "  ")
        indent = len(norm) - len(norm.lstrip(" "))
        stripped = norm.strip()
        if ":" not in stripped:
            continue
        key, val = stripped.split(":", 1)
        key = key.strip()
        val_clean = _clean_yaml_val(val)
        while stack and stack[-1][0] >= indent:
            stack.pop()
        stack.append((indent, key))
        path = ".".join(k for _, k in stack)
        if val_clean != "":
            flat[path] = val_clean
    return flat


def _is_true(v: str) -> bool:
    return v.strip().lower() in ("true", "yes", "1", "on")


def _is_false(v: str) -> bool:
    return v.strip().lower() in ("false", "no", "0", "off")


def audit_postal_yml(text: str) -> dict:
    cfg = parse_nested_yaml(text)
    findings = []

    def add(rule_id, severity, key, message, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "key": key,
            "message": message, "remediation": remediation,
        })

    # PST-001: Plaintext HTTP web protocol on non-loopback host
    proto = cfg.get("web.protocol", "").lower()
    host = cfg.get("web.host", "").lower()
    if proto == "http" and host not in LOOPBACK:
        add("PST-001", "HIGH", "web.protocol",
            f"Postal web UI is served over plaintext HTTP on '{host or 'unspecified'}'.",
            "Set web.protocol: https behind a TLS-terminating reverse proxy.")

    # PST-002: Weak Rails secret_key
    sk = cfg.get("rails.secret_key", "")
    if sk.lower() in WEAK_SECRETS or len(sk) < 32:
        add("PST-002", "CRITICAL", "rails.secret_key",
            f"rails.secret_key is weak or shorter than 32 hex/random chars (len={len(sk)}).",
            "Generate a 128-char hex secret via `openssl rand -hex 64`.")

    # PST-003: Non-production Rails environment
    env = cfg.get("rails.environment", "production").lower()
    if env != "production":
        add("PST-003", "HIGH", "rails.environment",
            f"rails.environment is '{env}', enabling verbose errors and dev middleware.",
            "Set rails.environment: production.")

    # PST-004: Weak main_db or message_db password
    for db_key in ("main_db.password", "message_db.password"):
        pw = cfg.get(db_key, "")
        if pw.lower() in WEAK_SECRETS or len(pw) < 12:
            add("PST-004", "CRITICAL", db_key,
                f"Database password at '{db_key}' is weak or shorter than 12 characters.",
                f"Set a strong unique >=16-char password for {db_key}.")

    # PST-005: Inbound SMTP TLS disabled
    if _is_false(cfg.get("smtp_server.tls_enabled", "false")):
        add("PST-005", "HIGH", "smtp_server.tls_enabled",
            "Inbound SMTP STARTTLS is disabled, exposing mail traffic in cleartext.",
            "Enable smtp_server.tls_enabled: true with valid certificate and key paths.")

    # PST-006: Missing DKIM signing key path
    if not cfg.get("signing.private_key_path", "").strip():
        add("PST-006", "MEDIUM", "signing.private_key_path",
            "No DKIM signing private key path configured; outbound mail integrity is degraded.",
            "Set signing.private_key_path to a protected RSA/Ed25519 PEM key.")

    # PST-007: Wildcard web bind address (IPv4 0.0.0.0 or IPv6 ::) with HTTP
    if cfg.get("web_server.bind_address", "").strip() in ("0.0.0.0", "::") and proto == "http":
        add("PST-007", "MEDIUM", "web_server.bind_address",
            f"web_server binds {cfg.get('web_server.bind_address').strip()} while web.protocol is HTTP.",
            "Bind web_server.bind_address to 127.0.0.1 behind a TLS reverse proxy.")

    sev_w = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(sev_w[f["severity"]] for f in findings))
    return {"score": score, "passed": len(findings) == 0, "finding_count": len(findings), "findings": findings}


def run_self_test():
    bad = """
web:
  host: mail.example.com
  protocol: http # insecure
web_server:
  bind_address: "::"
rails:
  environment: development
  secret_key: postal
main_db:
  password: secret
message_db:
  password: password
smtp_server:
  tls_enabled: false
signing:
  private_key_path: ""
"""
    r_bad = audit_postal_yml(bad)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    expected = {"PST-001", "PST-002", "PST-003", "PST-004", "PST-005", "PST-006", "PST-007"}
    assert ids == expected, f"Expected {expected}, got {ids}"

    good = """
web:
  host: mail.example.com
  protocol: https
web_server:
  bind_address: 127.0.0.1
rails:
  environment: production
  secret_key: "a1b2c3d4e5f60718293a4b5c6d7e8f90\\"a1b2c3d4e5f60718293a4b5c6d7e8f90"
main_db:
  password: 'Strong''MainDb#Pass2027'
message_db:
  password: "StrongMsgDb#Pass2027"
smtp_server:
  tls_enabled: true
signing:
  private_key_path: "/opt/postal/config/signing.key"
"""
    r_ok = audit_postal_yml(good)
    assert r_ok["passed"] and r_ok["score"] == 100, f"Expected pass, got {r_ok}"
    print("POSTAL AUDITOR SELF-TEST PASS (7 rules + escaped quotes & IPv6 :: bind)")


def main():
    ap = argparse.ArgumentParser(description="Audit Postal postal.yml configuration.")
    ap.add_argument("file", nargs="?", help="Path to postal.yml")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.file:
        ap.error("Provide a postal.yml path or --self-test")
    with open(args.file, "r", encoding="utf-8") as fh:
        res = audit_postal_yml(fh.read())
    print(json.dumps(res, indent=2))
    sys.exit(0 if res["passed"] else 1)


if __name__ == "__main__":
    main()
