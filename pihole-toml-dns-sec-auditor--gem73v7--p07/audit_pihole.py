#!/usr/bin/env python3
"""Offline security auditor for Pi-hole v6 pihole.toml (stdlib tomllib)."""
import argparse, json, re, sys, tomllib
from pathlib import Path

def _token_flags(tok: str) -> str:
    m = re.search(r"([a-zA-Z]+)$", tok.strip())
    return m.group(1).lower() if m else ""

def audit_toml_text(text: str):
    data = tomllib.loads(text)
    findings = []

    dns = data.get("dns") or {}
    if isinstance(dns, dict):
        mode = str(dns.get("listeningMode") or "").upper()
        if mode == "ALL":
            findings.append({"rule": "PIH-001", "severity": "CRITICAL", "path": "dns.listeningMode",
                             "message": "listeningMode='ALL' risks creating an open DNS resolver if port 53 is exposed; prefer LOCAL or SINGLE."})
        if dns.get("dnssec") is False:
            findings.append({"rule": "PIH-002", "severity": "MEDIUM", "path": "dns.dnssec",
                             "message": "DNSSEC validation is disabled (dns.dnssec = false)."})
        rl = dns.get("rateLimit") or {}
        if isinstance(rl, dict) and isinstance(rl.get("count"), (int, float)) and not isinstance(rl.get("count"), bool) and rl.get("count") <= 0:
            findings.append({"rule": "PIH-003", "severity": "HIGH", "path": "dns.rateLimit.count",
                             "message": "DNS rate limiting is disabled (count <= 0), increasing amplification/DoS risk."})
        if dns.get("bogusPriv") is False:
            findings.append({"rule": "PIH-004", "severity": "MEDIUM", "path": "dns.bogusPriv",
                             "message": "bogusPriv = false leaks private RFC1918 reverse-DNS lookups upstream."})
        if dns.get("domainNeeded") is False:
            findings.append({"rule": "PIH-005", "severity": "LOW", "path": "dns.domainNeeded",
                             "message": "domainNeeded = false forwards bare hostnames without dots to upstream DNS."})

    ws = data.get("webserver") or {}
    if isinstance(ws, dict):
        port_cfg = str(ws.get("port") or "")
        tokens = [t.strip() for t in port_cfg.split(",") if t.strip()]
        if tokens:
            flags_list = [_token_flags(t) for t in tokens]
            has_tls = any("s" in fl for fl in flags_list)
            plaintext_non_redirect = [t for t, fl in zip(tokens, flags_list) if "s" not in fl and "r" not in fl]
            if not has_tls or plaintext_non_redirect:
                findings.append({"rule": "PIH-006", "severity": "HIGH", "path": "webserver.port",
                                 "message": f"Webserver ports `{port_cfg}` lack HTTPS ('s') or expose non-redirect plaintext listener(s): {plaintext_non_redirect}."})
        api = ws.get("api")
        if isinstance(api, dict):
            if "pwhash" not in api or str(api.get("pwhash") or "").strip() == "":
                findings.append({"rule": "PIH-007", "severity": "CRITICAL", "path": "webserver.api.pwhash",
                                 "message": "Missing or empty webserver.api.pwhash disables authentication for the Pi-hole admin API."})
            if api.get("app_sudo") is True:
                findings.append({"rule": "PIH-008", "severity": "HIGH", "path": "webserver.api.app_sudo",
                                 "message": "app_sudo = true grants elevated privileges to app-password sessions."})
        sess = ws.get("session") or {}
        if isinstance(sess, dict):
            timeout = sess.get("timeout")
            if isinstance(timeout, (int, float)) and timeout > 86400:
                findings.append({"rule": "PIH-009", "severity": "MEDIUM", "path": "webserver.session.timeout",
                                 "message": f"Session timeout ({timeout}s) exceeds 24h (86400s)."})

    misc = data.get("misc") or {}
    if isinstance(misc, dict):
        if misc.get("privacyLevel") == 0:
            findings.append({"rule": "PIH-010", "severity": "LOW", "path": "misc.privacyLevel",
                             "message": "privacyLevel = 0 stores full client query history and IP mapping."})

    return findings

def self_test():
    bad = """
[dns]
listeningMode = "ALL"
dnssec = false
bogusPriv = false
domainNeeded = false
[dns.rateLimit]
count = 0
interval = 60
[webserver]
port = "80o,[::]:80o"
[webserver.api]
pwhash = ""
app_sudo = true
[webserver.session]
timeout = 604800
[misc]
privacyLevel = 0
"""
    good = """
[dns]
listeningMode = "LOCAL"
dnssec = true
bogusPriv = true
domainNeeded = true
[dns.rateLimit]
count = 1000
interval = 60
[webserver]
port = "80r,443so,[::]:443so"
[webserver.api]
pwhash = "$BALLOON-SHA256$v=1$s=1024,t=32$abc$def"
app_sudo = false
[webserver.session]
timeout = 1800
[misc]
privacyLevel = 2
"""
    fb = audit_toml_text(bad)
    rb = {f["rule"] for f in fb}
    for i in range(1, 11):
        code = f"PIH-{i:03d}"
        assert code in rb, f"Missing {code} in {rb}"
    fg = audit_toml_text(good)
    assert len(fg) == 0, f"Expected 0 findings on secure pihole.toml, got {fg}"
    # V3 regression checks: mixed TLS + non-redirect HTTP, negative rateLimit, missing pwhash
    fv3 = audit_toml_text("""
[dns.rateLimit]
count = -5
[webserver]
port = "443s,80o"
[webserver.api]
app_sudo = false
""")
    rv3 = {f["rule"] for f in fv3}
    for r in ("PIH-003", "PIH-006", "PIH-007"):
        assert r in rv3, f"V3 regression missing {r}: {fv3}"
    print(f"PIHOLE AUDITOR SELF-TEST PASS: insecure={len(fb)} findings, secure=0 findings, v3_edge=PASS")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Audit Pi-hole v6 pihole.toml")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.file:
        self_test()
    else:
        res = audit_toml_text(Path(args.file).read_text(encoding="utf-8"))
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            for f in res:
                print(f"[{f['severity']}] {f['rule']} ({f['path']}): {f['message']}")
        sys.exit(1 if res else 0)
