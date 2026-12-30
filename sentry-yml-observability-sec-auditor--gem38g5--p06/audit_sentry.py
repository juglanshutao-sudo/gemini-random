#!/usr/bin/env python3
"""Self-Hosted Sentry config.yml static security auditor (V3 hardened)."""
import argparse, json, re
from pathlib import Path
from urllib.parse import urlparse

ENV_REF_RE = re.compile(r"^\$\{[A-Za-z_][A-Za-z0-9_]*\}$")

def strip_comment(val: str) -> str:
    q, out, i = None, [], 0
    while i < len(val):
        ch = val[i]
        if q:
            out.append(ch)
            if ch == "\\" and i + 1 < len(val):
                out.append(val[i + 1]); i += 2; continue
            if ch == q: q = None
        else:
            if ch in ("'", '"'): q = ch; out.append(ch)
            elif ch == "#" and (i == 0 or val[i - 1].isspace()): break
            else: out.append(ch)
        i += 1
    return "".join(out).strip()

def unq(v: str) -> str:
    v = v.strip()
    return v[1:-1] if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"') else v

def parse_yaml(text: str):
    stack, data = [], {}
    for idx, raw in enumerate(text.splitlines(), 1):
        cleaned = strip_comment(raw)
        if not cleaned or cleaned.startswith("#"): continue
        indent = len(raw) - len(raw.lstrip(" "))
        line = cleaned.strip()
        if ":" not in line or line.startswith("- "): continue
        k, v = line.split(":", 1)
        k, v = unq(k), unq(v)
        while stack and stack[-1][0] >= indent: stack.pop()
        path = ".".join([x[1] for x in stack] + [k])
        if not v: stack.append((indent, k))
        else: data.setdefault(path, []).append((v, idx))
    return data

def audit_sentry(text: str):
    data = parse_yaml(text)
    findings = []
    def add(r, s, m, ln=0): findings.append({"rule": r, "severity": s, "message": m, "line": ln})
    def last(k, d=""): return data[k][-1] if k in data else (d, 0)

    if "system.secret-key" not in data:
        add("SNT-SEC-01", "CRITICAL", "system.secret-key is missing", 0)
    else:
        for val, ln in data["system.secret-key"]:
            if not val or not ENV_REF_RE.match(val):
                add("SNT-SEC-01", "CRITICAL", "system.secret-key is hardcoded; use ${ENV_VAR}", ln)

    url, ln = last("system.url-prefix", "")
    if not url.lower().startswith("https://"):
        add("SNT-TLS-01", "CRITICAL", f"system.url-prefix ({url!r}) does not enforce HTTPS", ln)

    reg, ln = last("auth.allow-registration", "true")
    if reg.lower() in ("true", "1", "yes"):
        add("SNT-AUTH-01", "HIGH", "auth.allow-registration is enabled (open self-registration)", ln)

    mtls, ln = last("mail.use-tls", "false")
    if mtls.lower() not in ("true", "1", "yes"):
        add("SNT-MAIL-01", "MEDIUM", "mail.use-tls is not enabled", ln)

    for sk in ("mail.password", "filestore.options.secret_key", "redis.clusters.default.password"):
        for val, ln in data.get(sk, []):
            if val and not ENV_REF_RE.match(val):
                add("SNT-SEC-02", "CRITICAL", f"{sk} contains a hardcoded credential; use ${{ENV_VAR}}", ln)

    iurl, ln = last("system.internal-url-prefix", "")
    if iurl.lower().startswith("http://"):
        host = (urlparse(iurl).hostname or "").lower()
        if host not in ("127.0.0.1", "localhost", "::1"):
            add("SNT-NET-01", "MEDIUM", f"system.internal-url-prefix uses plaintext HTTP on non-loopback host: {iurl}", ln)

    return findings

def self_test():
    insecure = """
"system.secret-key": 'hardcoded-sentry-secret'
system.url-prefix: 'http://sentry.example.com'
system.internal-url-prefix: 'http://127.0.0.1.evil.com:9000'
auth.allow-registration: true
mail.use-tls: false
mail.password: 'smtp_plain_pw'
filestore.options:
  secret_key: 'aws_plain_secret'
"""
    hardened = """
"system.secret-key": ${SENTRY_SECRET_KEY}
system.url-prefix: 'https://sentry.example.com' # prod
system.internal-url-prefix: 'http://127.0.0.1:9000'
auth.allow-registration: false
mail.use-tls: yes
mail.password: ${SMTP_PASSWORD}
filestore.options:
  secret_key: ${S3_SECRET_KEY}
"""
    f_in = audit_sentry(insecure)
    f_ok = audit_sentry(hardened)
    assert len(f_in) == 7, f"Expected 7, got {len(f_in)}: {f_in}"
    assert len(f_ok) == 0, f"Expected 0, got {len(f_ok)}: {f_ok}"
    print(f"[PASS] Sentry auditor V3 self-test passed (insecure={len(f_in)}, hardened={len(f_ok)})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test: self_test()
    elif args.file: print(json.dumps(audit_sentry(Path(args.file).read_text(encoding="utf-8")), indent=2))
    else: ap.print_help()
