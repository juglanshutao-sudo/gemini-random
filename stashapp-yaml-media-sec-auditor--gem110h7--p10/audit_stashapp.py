#!/usr/bin/env python3
"""StashApp Self-Hosted Media Server config.yml Security Auditor (gem110h7--p10)."""
import argparse, json, math, re, sys
from urllib.parse import urlparse

def _strip_yaml_scalar(val: str) -> str:
    val = val.strip()
    if not val:
        return ""
    if val[0] in ('"', "'"):
        q = val[0]
        out = []
        i = 1
        while i < len(val):
            ch = val[i]
            if q == '"' and ch == "\\" and i + 1 < len(val):
                out.append(val[i + 1])
                i += 2
                continue
            if ch == q:
                return "".join(out)
            out.append(ch)
            i += 1
        return "".join(out)
    return re.sub(r"\s+#.*$", "", val).strip()

def parse_simple_yaml(text: str) -> dict:
    """Zero-dependency safe YAML subset parser for flat & list StashApp config.yml keys."""
    cfg = {}
    current_list_key = None
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        m_item = re.match(r"^\s+-\s+(.*)$", raw)
        if m_item and current_list_key is not None:
            cfg[current_list_key].append(_strip_yaml_scalar(m_item.group(1)))
            continue
        m_kv = re.match(r"^([A-Za-z0-9_\-]+)\s*:\s*(.*)$", raw)
        if m_kv:
            k = m_kv.group(1).strip()
            raw_v = m_kv.group(2).strip()
            if raw_v == "" or raw_v.startswith("#"):
                cfg[k] = []
                current_list_key = k
            else:
                current_list_key = None
                cfg[k] = _strip_yaml_scalar(raw_v)
    return cfg

def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())

def is_loopback(host: str) -> bool:
    h = (host or "").strip().lower().strip("[]")
    return h in ("localhost", "127.0.0.1", "::1")

def is_weak_secret(val: str, min_len: int = 24) -> bool:
    v = (val or "").strip()
    if len(v) < min_len:
        return True
    low = v.lower()
    for bad in ("changeme", "secret", "password", "default", "stash", "123456", "admin"):
        if bad in low:
            return True
    return shannon_entropy(v) < 3.0

def truthy(val) -> bool:
    return str(val or "").strip().lower() in ("1", "true", "yes", "on")

def audit_stashapp_yaml(text: str) -> list:
    cfg = parse_simple_yaml(text)
    findings = []

    def add(rule_id, severity, key, msg, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "key": key,
            "message": msg, "remediation": remediation,
        })

    # ST-001: host exposed on 0.0.0.0 / non-loopback without auth
    host = str(cfg.get("host", "0.0.0.0"))
    username = str(cfg.get("username", "")).strip()
    password = str(cfg.get("password", "")).strip()
    exposed = not is_loopback(host)
    if exposed and (not username or not password):
        add("ST-001", "CRITICAL", "username/password",
            f"StashApp binds to non-loopback host '{host}' without authentication credentials.",
            "Set both username and bcrypt-hashed password, or bind host: 127.0.0.1 behind an authenticated reverse proxy.")

    # ST-002: Plaintext (non-bcrypt) password in config.yml
    if password and not password.startswith(("$2a$", "$2b$", "$2y$")):
        add("ST-002", "CRITICAL", "password",
            "Password field is not a bcrypt hash ($2a$/$2b$/$2y$); plaintext credentials may be stored.",
            "Configure password via Stash UI so it is stored as a bcrypt hash.")

    # ST-003: jwt_secret_key missing or weak
    jwt_sec = str(cfg.get("jwt_secret_key", ""))
    if not jwt_sec:
        add("ST-003", "CRITICAL", "jwt_secret_key",
            "Missing jwt_secret_key for session token signing.",
            "Set a random >=32-char jwt_secret_key.")
    elif is_weak_secret(jwt_sec, min_len=32):
        add("ST-003", "CRITICAL", "jwt_secret_key",
            f"Weak jwt_secret_key (len={len(jwt_sec)}, entropy={shannon_entropy(jwt_sec):.2f}).",
            "Regenerate a cryptographically random >=32-char jwt_secret_key.")

    # ST-004: session_store_key missing or weak
    sess_sec = str(cfg.get("session_store_key", ""))
    if not sess_sec:
        add("ST-004", "HIGH", "session_store_key",
            "Missing session_store_key for cookie encryption.",
            "Set a random >=32-char session_store_key.")
    elif is_weak_secret(sess_sec, min_len=32):
        add("ST-004", "HIGH", "session_store_key",
            f"Weak session_store_key (len={len(sess_sec)}).",
            "Regenerate a random >=32-char session_store_key.")

    # ST-005: api_key strength
    api_key = str(cfg.get("api_key", ""))
    if api_key and is_weak_secret(api_key, min_len=32):
        add("ST-005", "HIGH", "api_key",
            "Configured api_key is weak or short.",
            "Generate a new high-entropy API key in Settings -> Security.")

    # ST-006: dangerous_allow_logout_without_login
    if truthy(cfg.get("dangerous_allow_logout_without_login", "")):
        add("ST-006", "MEDIUM", "dangerous_allow_logout_without_login",
            "dangerous_allow_logout_without_login is enabled.",
            "Disable this flag unless explicitly debugging SSO.")

    # ST-007: External bind without TLS
    if exposed and not str(cfg.get("ssl_cert", "")).strip():
        add("ST-007", "HIGH", "host/ssl_cert",
            f"Bound to non-loopback host '{host}' without native TLS (ssl_cert).",
            "Bind host: 127.0.0.1 behind a TLS reverse proxy or configure ssl_cert/ssl_key.")

    # ST-008: scraper_cdp_path remote CDP (properly parsed with urlparse)
    cdp = str(cfg.get("scraper_cdp_path", "")).strip()
    if cdp:
        try:
            u = urlparse(cdp)
        except ValueError:
            u = None
        if u and u.scheme == "http" and not is_loopback(u.hostname or ""):
            add("ST-008", "HIGH", "scraper_cdp_path",
                f"Remote Chrome DevTools Protocol endpoint '{cdp}' uses cleartext HTTP.",
                "Keep CDP bound to localhost or tunnel over SSH/TLS.")

    # ST-009: log_level trace/debug
    lvl = str(cfg.get("log_level", "")).strip().lower()
    if lvl in ("trace", "debug"):
        add("ST-009", "LOW", "log_level",
            f"log_level={lvl} may log sensitive tokens or file paths.",
            "Set log_level: Info or Warning in production.")

    return findings

def run_self_test():
    insecure = """
host: 0.0.0.0
port: 9999
username: ""
password: "plaintextpassword"
jwt_secret_key: "changeme" # inline comment
session_store_key: "short"
api_key: "stash123"
dangerous_allow_logout_without_login: true
scraper_cdp_path: http://chrome.internal:9222
log_level: Trace
"""
    f_bad = audit_stashapp_yaml(insecure)
    ids_bad = {f["rule_id"] for f in f_bad}
    for req in ("ST-001", "ST-002", "ST-003", "ST-004", "ST-005", "ST-006", "ST-007", "ST-008", "ST-009"):
        assert req in ids_bad, f"Missing expected rule {req} in {ids_bad}"

    secure = """
host: 127.0.0.1
port: 9999
username: "media_admin"
password: "$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy"
jwt_secret_key: "6kL9mN2pQ5rT8vW1xY4zA7bC0dE3fG6h" # production key
session_store_key: "3jH6gF9dS2aP5oI8uY1tR4eW7qM0nB3v"
api_key: "8zX5cV2bN9mK6jH3gF0dS7aP4oI1uY8t"
scraper_cdp_path: "http://[::1]:9222"
dangerous_allow_logout_without_login: false
log_level: Info
"""
    f_ok = audit_stashapp_yaml(secure)
    assert len(f_ok) == 0, f"Expected 0 findings on secure config, got {f_ok}"
    print(f"SELF-TEST PASS: insecure={len(f_bad)} findings ({sorted(ids_bad)}), secure=0 findings")

def main():
    ap = argparse.ArgumentParser(description="Audit StashApp config.yml security configuration.")
    ap.add_argument("yaml_file", nargs="?", help="Path to config.yml")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-test")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.yaml_file:
        ap.error("Provide yaml_file or --self-test")
    with open(args.yaml_file, "r", encoding="utf-8") as fh:
        findings = audit_stashapp_yaml(fh.read())
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0)

if __name__ == "__main__":
    main()
