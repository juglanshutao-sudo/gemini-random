#!/usr/bin/env python3
"""
P05: Actual Budget Self-Hosted Server (config.json / .env) Security Auditor
Batch: 20261231-gem-56b8 (gem56b8)
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

LOOPBACK = {"localhost", "127.0.0.1", "::1"}
WEAK_SECRETS = {"", "changeme", "secret", "actual", "password", "123456"}
WILDCARD_PROXIES = {"*", "0.0.0.0/0", "::/0"}


def parse_input(text: str) -> dict:
    s = text.strip()
    if s.startswith("{"):
        obj = json.loads(s)
        if not isinstance(obj, dict):
            raise ValueError("JSON root must be an object")
        return {str(k).upper(): v for k, v in obj.items()}
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        line = re.sub(r"^export\s+", "", line)
        k, v = line.split("=", 1)
        k, v = k.strip().upper(), v.strip()
        if v and v[0] in ("'", '"'):
            q = v[0]
            i, out = 1, []
            while i < len(v):
                if v[i] == "\\" and i + 1 < len(v):
                    out.append(v[i + 1]); i += 2; continue
                if v[i] == q:
                    break
                out.append(v[i]); i += 1
            v = "".join(out)
        elif " #" in v:
            v = v.split(" #", 1)[0].strip()
        env[k] = v
    return env


def _normalize_list(val) -> list:
    if val is None:
        return []
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    return [x.strip() for x in str(val).split(",") if x.strip()]


def audit_config(cfg: dict) -> list:
    findings = []

    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    # 1. Non-loopback bind without valid HTTPS cert/key
    host = str(cfg.get("ACTUAL_HOSTNAME", cfg.get("HOSTNAME", "127.0.0.1"))).strip().lower()
    https_obj = cfg.get("HTTPS")
    has_https_obj = isinstance(https_obj, dict) and bool(https_obj.get("key") and https_obj.get("cert"))
    has_https = bool(cfg.get("ACTUAL_HTTPS_KEY") and cfg.get("ACTUAL_HTTPS_CERT")) or has_https_obj
    if host not in LOOPBACK and not has_https:
        add("ACT-NO-HTTPS-EXPOSED", "HIGH", f"Actual Budget binds to non-loopback '{host}' without HTTPS key/cert.",
            "Bind to 127.0.0.1 behind a TLS reverse proxy or configure ACTUAL_HTTPS_KEY and ACTUAL_HTTPS_CERT.")

    # 2. Wildcard trusted proxies (supports both JSON list and comma-separated env string)
    proxy_list = _normalize_list(cfg.get("ACTUAL_TRUSTED_PROXIES", cfg.get("TRUSTEDPROXIES", "")))
    has_wildcard_proxy = any(p in WILDCARD_PROXIES for p in proxy_list)
    if has_wildcard_proxy:
        add("ACT-WILDCARD-PROXIES", "HIGH", f"trustedProxies={proxy_list} trusts spoofed X-Forwarded-* headers from any IP.",
            "Restrict trustedProxies to exact reverse-proxy loopback/CIDR addresses.")

    # 3. OpenID enabled (flat env or nested JSON openId object) with HTTP discovery URL or weak client_secret
    oid_obj = cfg.get("OPENID") if isinstance(cfg.get("OPENID"), dict) else {}
    oid_url = str(cfg.get("ACTUAL_OPENID_DISCOVERY_URL") or oid_obj.get("discoveryURL") or oid_obj.get("discoveryUrl") or "").strip()
    if oid_url:
        try:
            u = urlparse(oid_url)
            if u.scheme == "http" and (u.hostname or "").lower() not in LOOPBACK:
                add("ACT-OPENID-HTTP", "HIGH", f"OpenID discoveryURL uses plaintext HTTP ('{oid_url}').",
                    "Use HTTPS for OpenID Connect discovery and callback URLs.")
        except ValueError:
            add("ACT-OPENID-HTTP", "HIGH", f"OpenID discoveryURL is malformed ('{oid_url}').",
                "Provide a valid HTTPS OpenID discovery URL.")
        cs = str(cfg.get("ACTUAL_OPENID_CLIENT_SECRET") or oid_obj.get("client_secret") or oid_obj.get("clientSecret") or "").strip()
        if cs.lower() in WEAK_SECRETS or len(cs) < 16:
            add("ACT-OPENID-WEAK-SECRET", "CRITICAL", "OpenID client_secret is missing, default, or < 16 chars.",
                "Rotate OIDC client secret to a >= 32-char random value.")

    # 4. Excessive upload size limit (> 50 MB DoS risk)
    raw_lim = cfg.get("ACTUAL_UPLOAD_FILE_SIZE_LIMIT_MB", "20")
    try:
        lim = int(raw_lim)
        if lim > 50 or lim <= 0:
            add("ACT-UPLOAD-LIMIT", "MEDIUM", f"ACTUAL_UPLOAD_FILE_SIZE_LIMIT_MB={lim} is unsafe (<=0 or >50 MB).",
                "Keep upload size limit within 10–50 MB to prevent disk/memory exhaustion.")
    except (ValueError, TypeError):
        add("ACT-UPLOAD-LIMIT", "LOW", f"ACTUAL_UPLOAD_FILE_SIZE_LIMIT_MB='{raw_lim}' is not a valid integer.",
            "Set ACTUAL_UPLOAD_FILE_SIZE_LIMIT_MB to an integer (e.g., 20).")

    # 5. Header-based auth enabled without strict proxy restriction
    methods = [m.lower() for m in _normalize_list(cfg.get("ACTUAL_ALLOWED_LOGIN_METHODS", cfg.get("ALLOWEDLOGINMETHODS", cfg.get("ACTUAL_LOGIN_METHOD", "password"))))]
    if "header" in methods and (not proxy_list or has_wildcard_proxy):
        add("ACT-HEADER-AUTH-OPEN", "CRITICAL", "Header-based authentication enabled without restricted trusted proxies.",
            "Only enable header auth when trustedProxies is locked to a single authenticating proxy.")

    # 6. Debug logging enabled (case-insensitive)
    if str(cfg.get("DEBUG", "")).strip().lower() not in {"", "false", "0"}:
        add("ACT-DEBUG-ENABLED", "LOW", "DEBUG logging is enabled in production.",
            "Unset DEBUG or set DEBUG=false in production.")

    return findings


def self_test() -> int:
    insecure = '''
ACTUAL_HOSTNAME=0.0.0.0
ACTUAL_TRUSTED_PROXIES=*
ACTUAL_OPENID_DISCOVERY_URL="http://idp.example.com/.well-known/openid-configuration" # inline
ACTUAL_OPENID_CLIENT_SECRET=changeme
ACTUAL_UPLOAD_FILE_SIZE_LIMIT_MB=500
ACTUAL_ALLOWED_LOGIN_METHODS=password,header
DEBUG=actual:*
'''
    insecure_json = json.dumps({
        "hostname": "0.0.0.0",
        "https": {},
        "trustedProxies": ["*"],
        "allowedLoginMethods": ["header"],
        "openId": {"discoveryURL": "http://idp.example.com/oid", "client_secret": "short"},
        "DEBUG": "FALSE",
    })
    hardened = '''
ACTUAL_HOSTNAME=127.0.0.1
ACTUAL_TRUSTED_PROXIES=127.0.0.1/32
ACTUAL_OPENID_DISCOVERY_URL=https://idp.example.com/.well-known/openid-configuration
ACTUAL_OPENID_CLIENT_SECRET=K9xR4mQ7vL2pZ8wN5yB3cD6fG1hJ0kL9
ACTUAL_UPLOAD_FILE_SIZE_LIMIT_MB=20
ACTUAL_ALLOWED_LOGIN_METHODS=openid
DEBUG=FALSE
'''
    f_bad = audit_config(parse_input(insecure))
    f_json = audit_config(parse_input(insecure_json))
    f_good = audit_config(parse_input(hardened))
    assert len(f_bad) == 7, f"Expected 7, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_json) == 5, f"Expected 5 JSON findings, got {len(f_json)}: {[x['id'] for x in f_json]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    print(f"ACTUAL BUDGET SELF-TEST PASS: insecure_env={len(f_bad)}, insecure_json={len(f_json)}, hardened={len(f_good)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Actual Budget Security Auditor")
    ap.add_argument("config", nargs="?", help="Path to config.json or .env")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    if not args.config:
        ap.error("Provide config path or --self-test")
    try:
        cfg = parse_input(Path(args.config).read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"ERROR: failed to parse {args.config}: {exc}", file=sys.stderr)
        sys.exit(2)
    findings = audit_config(cfg)
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0)


if __name__ == "__main__":
    main()
