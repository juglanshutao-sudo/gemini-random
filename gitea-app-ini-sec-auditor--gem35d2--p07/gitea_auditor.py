#!/usr/bin/env python3
"""Gitea app.ini Git Server Security Auditor (V3 hardened)."""
import argparse, json, re, sys

ENV_REF_RE = re.compile(r"^\$\{[A-Za-z_][A-Za-z0-9_]*\}$")
UNSAFE_WEBHOOK_TOKENS = {"*", "private", "loopback", "local", "localhost", "127.0.0.1", "169.254.169.254", "::1"}

def strip_ini_value(raw_v):
    v = raw_v.strip()
    if not v:
        return ""
    if v[0] in ("'", '"'):
        q = v[0]
        end = v.find(q, 1)
        return v[1:end] if end != -1 else v[1:]
    return re.split(r"\s+[#;]", v, maxsplit=1)[0].strip()

def parse_ini(text):
    sections = {}
    cur = "default"
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            cur = line[1:-1].strip().lower()
            sections.setdefault(cur, {})
            continue
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        sections.setdefault(cur, {})[k.strip().upper()] = (strip_ini_value(v), lineno)
    return sections

def audit_gitea(text):
    sec = parse_ini(text)
    findings = []
    def add(rule, sev, ln, msg):
        findings.append({"rule": rule, "severity": sev, "line": ln, "message": msg})
    def get(section, key, default=""):
        return sec.get(section, {}).get(key, (default, 0))

    il, ln = get("security", "INSTALL_LOCK", "false")
    if il.lower() != "true":
        add("GITEA-001", "CRITICAL", ln, "[security] INSTALL_LOCK is not true.")
    sk, ln = get("security", "SECRET_KEY", "")
    if not sk or (not ENV_REF_RE.match(sk) and len(sk) < 32):
        add("GITEA-002", "CRITICAL", ln, "[security] SECRET_KEY is missing, weak (<32 chars), or not referenced via ${ENV}.")
    for tok_key in ("INTERNAL_TOKEN", "JWT_SECRET"):
        if tok_key in sec.get("security", {}):
            tv, tln = sec["security"][tok_key]
            if not tv or (not ENV_REF_RE.match(tv) and len(tv) < 32):
                add("GITEA-002", "CRITICAL", tln, f"[security] {tok_key} is missing or weak (<32 chars).")
    proto, ln = get("server", "PROTOCOL", "http")
    if proto.lower() == "http":
        add("GITEA-003", "HIGH", ln, "[server] PROTOCOL=http transmits credentials/tokens without TLS.")
    pprof, ln = get("server", "ENABLE_PPROF", "false")
    if pprof.lower() == "true":
        add("GITEA-004", "HIGH", ln, "[server] ENABLE_PPROF=true exposes Go profiling endpoints.")
    dis_reg, ln = get("service", "DISABLE_REGISTRATION", "false")
    ext_only, _ = get("service", "ALLOW_ONLY_EXTERNAL_REGISTRATION", "false")
    if dis_reg.lower() != "true" and ext_only.lower() != "true":
        add("GITEA-005", "MEDIUM", ln, "[service] Open self-registration enabled (DISABLE_REGISTRATION=false).")
    csec, ln = get("session", "COOKIE_SECURE", "false")
    if csec.lower() != "true":
        add("GITEA-006", "HIGH", ln, "[session] COOKIE_SECURE is not true.")
    wh, ln = get("webhook", "ALLOWED_HOST_LIST", "")
    tokens = [t.strip().lower() for t in wh.split(",") if t.strip()]
    if any(t in UNSAFE_WEBHOOK_TOKENS or t.startswith("127.") or t.startswith("10.") or t.startswith("192.168.") or t.startswith("169.254.") for t in tokens):
        add("GITEA-007", "HIGH", ln, f"[webhook] ALLOWED_HOST_LIST permits wildcard/loopback/private targets ({wh}) (SSRF risk).")
    return findings

def self_test():
    bad = """
    [security]
    INSTALL_LOCK = false
    SECRET_KEY = shortkey
    [server]
    PROTOCOL = http
    ENABLE_PPROF = true
    [service]
    DISABLE_REGISTRATION = false
    [session]
    COOKIE_SECURE = false
    [webhook]
    ALLOWED_HOST_LIST = external, loopback
    """
    good = """
    [security]
    INSTALL_LOCK = true
    SECRET_KEY = "my_very_long_secret_with_#_hash_symbol_1234567890" ; inline comment
    INTERNAL_TOKEN = ${GITEA_INTERNAL_TOKEN}
    [server]
    PROTOCOL = https
    ENABLE_PPROF = false
    [service]
    DISABLE_REGISTRATION = true
    [session]
    COOKIE_SECURE = true
    [webhook]
    ALLOWED_HOST_LIST = hooks.private-partner.example.com
    """
    f1 = {x["rule"] for x in audit_gitea(bad)}
    f2 = audit_gitea(good)
    assert f1 == {"GITEA-001", "GITEA-002", "GITEA-003", "GITEA-004", "GITEA-005", "GITEA-006", "GITEA-007"}, f"Got {f1}"
    assert len(f2) == 0, f"Expected 0 findings, got {f2}"
    print("Gitea auditor --self-test: 2/2 PASSED (V3)")

def main():
    ap = argparse.ArgumentParser(description="Gitea app.ini security auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.file:
        ap.error("Provide an app.ini file or --self-test")
    with open(args.file, "r", encoding="utf-8") as fh:
        res = audit_gitea(fh.read())
    print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    sys.exit(1 if res else 0)

if __name__ == "__main__":
    main()
