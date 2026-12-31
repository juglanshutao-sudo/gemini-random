#!/usr/bin/env python3
"""
P05: Matrix Conduit Homeserver (conduit.toml) Security Auditor
Batch: 20270101-gem-80c5 (gem80c5)
"""
import argparse
import json
import re
import sys
import tomllib
from pathlib import Path

LOOPBACK = {"127.0.0.1", "::1", "localhost"}
WEAK_TOKENS = {"", "changeme", "secret", "conduit", "matrix", "token", "password", "123456"}


def audit_config(cfg: dict) -> list:
    findings = []

    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    g = cfg.get("global", cfg)
    if not isinstance(g, dict):
        raise ValueError("TOML [global] section must be a table")

    if g.get("allow_registration") is True:
        tok = str(g.get("registration_token", "") or "").strip()
        if not tok:
            add("CND-OPEN-REG-NOTOKEN", "CRITICAL", "allow_registration=true without registration_token allows unrestricted public signups.",
                "Set allow_registration=false or configure a >= 24-char random registration_token.")
        elif tok.lower() in WEAK_TOKENS or len(tok) < 16:
            add("CND-WEAK-REG-TOKEN", "HIGH", f"registration_token is weak or < 16 chars (len={len(tok)}).",
                "Generate a >= 24-char CSPRNG registration_token.")

    addr = str(g.get("address", "127.0.0.1")).strip().strip("[]").lower()
    tls = g.get("tls")
    has_tls = isinstance(tls, dict) and bool(tls.get("certs") and tls.get("key"))
    if addr not in LOOPBACK and not has_tls:
        add("CND-EXPOSED-NO-TLS", "HIGH", f"Conduit listens on non-loopback address '{addr}' without [global.tls] certs/key.",
            "Bind to 127.0.0.1 behind a TLS reverse proxy or configure [global.tls] certs & key.")

    mrs = g.get("max_request_size", 20_000_000)
    if isinstance(mrs, int) and not isinstance(mrs, bool) and (mrs > 50_000_000 or mrs <= 0):
        add("CND-EXCESSIVE-REQ-SIZE", "MEDIUM", f"max_request_size={mrs} bytes exceeds 50 MB safe ceiling (or <= 0).",
            "Keep max_request_size <= 20_000_000 (20 MB) to mitigate media upload DoS.")

    if g.get("allow_federation", True) is True:
        ts = g.get("trusted_servers", ["matrix.org"])
        if not isinstance(ts, list) or len(ts) == 0:
            add("CND-NO-TRUSTED-SERVERS", "MEDIUM", "allow_federation=true with empty trusted_servers impairs key verification.",
                "Configure trusted_servers (e.g., ['matrix.org']) or disable federation.")

    if g.get("allow_public_room_directory_without_auth") is True:
        add("CND-PUBLIC-DIR-NOAUTH", "MEDIUM", "allow_public_room_directory_without_auth=true leaks room directory to anonymous clients.",
            "Set allow_public_room_directory_without_auth=false.")

    if g.get("allow_public_room_directory_over_federation") is True:
        add("CND-PUBLIC-DIR-FED", "LOW", "allow_public_room_directory_over_federation=true exposes local public rooms to remote servers.",
            "Set allow_public_room_directory_over_federation=false for private homeservers.")

    log_cfg = str(g.get("log", "warn")).lower()
    if re.search(r"(?:^|[,=\s])(debug|trace)(?:$|[,\s])", log_cfg):
        add("CND-VERBOSE-LOG", "LOW", f"log='{g.get('log')}' enables debug/trace logging that may capture sensitive metadata.",
            "Use log='warn,state_res=warn' in production.")

    return findings


def self_test() -> int:
    insecure = """
[global]
server_name = "chat.example.com"
address = "0.0.0.0"
port = 6167
allow_registration = true
max_request_size = 200000000
allow_federation = true
trusted_servers = []
allow_public_room_directory_without_auth = true
allow_public_room_directory_over_federation = true
log = "debug"
"""
    hardened = """
[global]
server_name = "chat.example.com"
address = "127.0.0.1"
port = 6167
allow_registration = false
max_request_size = 20000000
allow_federation = true
trusted_servers = ["matrix.org"]
allow_public_room_directory_without_auth = false
allow_public_room_directory_over_federation = false
log = "warn"
"""
    f_bad = audit_config(tomllib.loads(insecure))
    f_good = audit_config(tomllib.loads(hardened))
    assert len(f_bad) == 7, f"Expected 7, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    print(f"CONDUIT SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Matrix Conduit conduit.toml Security Auditor")
    ap.add_argument("config", nargs="?", help="Path to conduit.toml")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    if not args.config:
        ap.error("Provide conduit.toml path or --self-test")
    try:
        cfg = tomllib.loads(Path(args.config).read_text(encoding="utf-8"))
        findings = audit_config(cfg)
    except Exception as exc:
        print(f"ERROR: failed to parse {args.config}: {exc}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0)


if __name__ == "__main__":
    main()
