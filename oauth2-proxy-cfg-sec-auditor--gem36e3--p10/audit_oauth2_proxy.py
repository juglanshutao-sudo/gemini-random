#!/usr/bin/env python3
"""Static security auditor for oauth2-proxy TOML/cfg configuration files."""
import json, re, sys
from pathlib import Path

ENV_REF_RE = re.compile(r"^\$\{[A-Z0-9_]+\}$")

def strip_comment(line: str) -> str:
    out, quote = [], None
    for i, ch in enumerate(line):
        if quote:
            out.append(ch)
            if ch == quote and (i == 0 or line[i - 1] != "\\"):
                quote = None
        else:
            if ch in ("'", '"'):
                quote = ch; out.append(ch)
            elif ch == "#" and (i == 0 or line[i - 1].isspace()):
                break
            else:
                out.append(ch)
    return "".join(out).strip()

def parse_cfg(text: str) -> dict:
    cfg = {}
    cur_k = None
    buf = []
    for raw in text.splitlines():
        line = strip_comment(raw)
        if not line:
            continue
        if cur_k is not None:
            buf.append(line)
            if "]" in line:
                cfg[cur_k] = " ".join(buf)
                cur_k, buf = None, []
            continue
        if line.startswith("[") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if "[" in v and "]" not in v:
            cur_k, buf = k, [v]
        else:
            cfg[k] = v.strip('"').strip("'")
    return cfg

def audit(text: str) -> list:
    c = parse_cfg(text)
    findings = []
    def add(rule, sev, msg):
        findings.append({"rule": rule, "severity": sev, "message": msg})

    if c.get("cookie_secure", "true").lower() != "true":
        add("O2P-CK-01", "HIGH", "cookie_secure is false; session cookie may leak over plaintext HTTP")
    if c.get("cookie_httponly", "true").lower() != "true":
        add("O2P-CK-02", "HIGH", "cookie_httponly is false; session cookie exposed to XSS")
    samesite = c.get("cookie_samesite", "").lower()
    if samesite not in ("lax", "strict"):
        add("O2P-CK-03", "MEDIUM", f"cookie_samesite='{samesite}' is missing or permissive (use lax or strict)")
    for sec in ("cookie_secret", "client_secret"):
        val = c.get(sec, "")
        if val and not ENV_REF_RE.match(val):
            add("O2P-SEC-01", "CRITICAL", f"{sec} contains a hardcoded literal instead of ${{ENV_VAR}}")
    email_doms = c.get("email_domains", "")
    if "*" in email_doms:
        add("O2P-AUTH-01", "HIGH", "email_domains contains wildcard '*'; restrict to verified organization domains")
    if c.get("ssl_insecure_skip_verify", "false").lower() == "true":
        add("O2P-TLS-01", "HIGH", "ssl_insecure_skip_verify=true disables upstream TLS certificate verification")
    if c.get("code_challenge_method", "").upper() != "S256":
        add("O2P-PKCE-01", "MEDIUM", "code_challenge_method is not set to S256 (PKCE protection)")
    return findings

INSECURE = """
cookie_secure = false
cookie_httponly = false
cookie_samesite = "none"
cookie_secret = "super-static-secret-123456"
client_secret = "oidc-literal-secret"
email_domains = ["*"]
ssl_insecure_skip_verify = true
"""

HARDENED = """
cookie_secure = true
cookie_httponly = true
cookie_samesite = "lax"
cookie_secret = "${OAUTH2_PROXY_COOKIE_SECRET}"
client_secret = "${OAUTH2_PROXY_CLIENT_SECRET}"
email_domains = ["example.org"]
ssl_insecure_skip_verify = false
code_challenge_method = "S256"
"""

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        fb, fg = audit(INSECURE), audit(HARDENED)
        assert len(fb) >= 7, f"Expected >=7 findings, got {fb}"
        assert len(fg) == 0, f"Expected 0 findings, got {fg}"
        print(f"[PASS] oauth2-proxy.cfg auditor self-test: insecure={len(fb)}, hardened={len(fg)}")
        sys.exit(0)
    if len(sys.argv) < 2:
        print("Usage: audit_oauth2_proxy.py <oauth2-proxy.cfg> | --self-test")
        sys.exit(2)
    print(json.dumps(audit(Path(sys.argv[1]).read_text(encoding="utf-8")), indent=2, ensure_ascii=False))
