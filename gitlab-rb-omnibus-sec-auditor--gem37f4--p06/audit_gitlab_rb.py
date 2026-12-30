#!/usr/bin/env python3
"""GitLab Omnibus gitlab.rb security auditor (V3 hardened)."""
import argparse, json, re
from pathlib import Path

ENV_REF_RE = re.compile(r"""^(?:ENV\[['"][A-Za-z0-9_]+['"]\]|ENV\.fetch\(\s*['"][A-Za-z0-9_]+['"](?:\s*,.*)?\))$""")

def strip_inline_comment(val: str) -> str:
    in_quote = None
    out = []
    for i, ch in enumerate(val):
        if in_quote:
            out.append(ch)
            if ch == in_quote and (i == 0 or val[i - 1] != "\\"):
                in_quote = None
        else:
            if ch in ("'", '"'):
                in_quote = ch
                out.append(ch)
            elif ch == "#" and (i == 0 or val[i - 1].isspace()):
                break
            else:
                out.append(ch)
    return "".join(out).strip()

def unq(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    return val

def parse_gitlab_rb(text: str):
    kv = {}
    for idx, raw in enumerate(text.splitlines(), 1):
        line = strip_inline_comment(raw.strip())
        if not line or line.startswith("#"):
            continue
        m = re.match(r"""^([a-zA-Z0-9_]+(?:\[['"][a-zA-Z0-9_.-]+['"]\])*)\s*=\s*(.+)$""", line)
        if m:
            kv[m.group(1).strip()] = (m.group(2).strip(), idx)
        else:
            m2 = re.match(r"""^([a-zA-Z0-9_]+)\s+(['"].*['"])$""", line)
            if m2:
                kv[m2.group(1).strip()] = (m2.group(2).strip(), idx)
    return kv

def audit_gitlab_rb(text: str):
    kv = parse_gitlab_rb(text)
    findings = []
    def add(rule, sev, msg, line=0):
        findings.append({"rule": rule, "severity": sev, "message": msg, "line": line})

    # GL-TLS-01: external_url must use https://
    eu_raw, eu_ln = kv.get("external_url", ("", 0))
    eu = unq(eu_raw)
    if not eu.lower().startswith("https://"):
        add("GL-TLS-01", "CRITICAL", "external_url is missing or not using HTTPS", eu_ln)

    # GL-TLS-02: redirect_http_to_https
    rh_raw, rh_ln = kv.get("nginx['redirect_http_to_https']", ("false", 0))
    if unq(rh_raw).lower() != "true":
        add("GL-TLS-02", "HIGH", "nginx['redirect_http_to_https'] is not enabled", rh_ln)

    # GL-HDR-01: HSTS max_age >= 15768000 (6 months minimum)
    hsts_raw, hsts_ln = kv.get("nginx['hsts_max_age']", ("0", 0))
    try:
        hsts_val = int(unq(hsts_raw))
    except ValueError:
        hsts_val = 0
    if hsts_val < 15768000:
        add("GL-HDR-01", "MEDIUM", f"nginx['hsts_max_age'] ({hsts_val}) is below minimum 15768000s", hsts_ln)

    # GL-AUTH-01: signup_enabled
    su_raw, su_ln = kv.get("gitlab_rails['gitlab_signup_enabled']", ("true", 0))
    if unq(su_raw).lower() != "false":
        add("GL-AUTH-01", "HIGH", "gitlab_rails['gitlab_signup_enabled'] is not disabled", su_ln)

    # GL-NET-01: prometheus listening on 0.0.0.0
    pm_raw, pm_ln = kv.get("prometheus['listen_address']", ("localhost:9090", 0))
    if "0.0.0.0" in unq(pm_raw):
        add("GL-NET-01", "HIGH", "prometheus['listen_address'] exposes metrics on 0.0.0.0", pm_ln)

    # GL-NET-02: postgresql listening on wildcard
    pg_raw, pg_ln = kv.get("postgresql['listen_address']", ("", 0))
    if unq(pg_raw) in ("*", "0.0.0.0"):
        add("GL-NET-02", "CRITICAL", "postgresql['listen_address'] listens on all interfaces", pg_ln)

    # GL-SEC-01: hardcoded secrets (db_password, smtp_password, ldap password)
    for k, (raw_v, ln) in kv.items():
        if any(s in k.lower() for s in ("password", "secret", "token")):
            if ENV_REF_RE.match(raw_v):
                continue
            v = unq(raw_v)
            if v:
                add("GL-SEC-01", "CRITICAL", f"{k} appears to contain a hardcoded secret; use ENV[...] or ENV.fetch(...)", ln)

    # GL-BAK-01: backup_keep_time configured
    bk_raw, bk_ln = kv.get("gitlab_rails['backup_keep_time']", ("0", 0))
    try:
        bk_val = int(unq(bk_raw))
    except ValueError:
        bk_val = 0
    if bk_val <= 0:
        add("GL-BAK-01", "LOW", "gitlab_rails['backup_keep_time'] is not configured (>0)", bk_ln)

    return findings

def self_test():
    insecure = """
external_url 'http://gitlab.example.com'
nginx['redirect_http_to_https'] = false
nginx['hsts_max_age'] = 1
gitlab_rails['gitlab_signup_enabled'] = true
prometheus['listen_address'] = '0.0.0.0:9090'
postgresql['listen_address'] = '*'
gitlab_rails['db_password'] = 'supersecret'
gitlab_rails['backup_keep_time'] = 0
"""
    hardened = """
external_url 'https://gitlab.example.com' # prod url
nginx['redirect_http_to_https'] = true
nginx['hsts_max_age'] = 31536000
gitlab_rails['gitlab_signup_enabled'] = false
prometheus['listen_address'] = '127.0.0.1:9090'
postgresql['listen_address'] = '127.0.0.1'
gitlab_rails['db_password'] = ENV.fetch('GITLAB_DB_PASSWORD')
gitlab_rails['smtp_password'] = ''
gitlab_rails['backup_keep_time'] = 604800
"""
    f_in = audit_gitlab_rb(insecure)
    f_ok = audit_gitlab_rb(hardened)
    assert len(f_in) == 8, f"Expected 8 insecure findings, got {len(f_in)}: {f_in}"
    assert len(f_ok) == 0, f"Expected 0 hardened findings, got {len(f_ok)}: {f_ok}"
    print(f"[PASS] GitLab Omnibus auditor self-test passed (insecure={len(f_in)}, hardened={len(f_ok)})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    elif args.file:
        print(json.dumps(audit_gitlab_rb(Path(args.file).read_text(encoding="utf-8")), indent=2))
    else:
        ap.print_help()
