#!/usr/bin/env python3
"""
P07: Kanidm Identity Management Server (server.toml) Security Auditor
Batch: 20261231-gem-71t5 (gem71t5)
"""
import argparse
import json
import sys
import tomllib
from pathlib import Path
from urllib.parse import urlparse

LOOPBACK = {"localhost", "127.0.0.1", "::1"}


def _extract_host(addr: str) -> str:
    s = addr.strip()
    if s.startswith("["):
        return s[1:].split("]", 1)[0].lower()
    if s.count(":") == 1:
        return s.rsplit(":", 1)[0].lower()
    return s.lower()


def audit_config(cfg: dict) -> list:
    if not isinstance(cfg, dict):
        raise ValueError("server.toml root must be a table")
    findings = []

    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    # 1. Missing TLS key/chain on bindaddress
    bind = str(cfg.get("bindaddress", "127.0.0.1:8443")).strip()
    tls_chain = str(cfg.get("tls_chain", "")).strip()
    tls_key = str(cfg.get("tls_key", "")).strip()
    if not tls_chain or not tls_key:
        add("KAN-NO-TLS", "CRITICAL", f"Kanidm bindaddress '{bind}' is missing tls_chain or tls_key.",
            "Configure valid PEM paths for tls_chain and tls_key (Kanidm requires HTTPS/TLS).")

    # 2. Plaintext HTTP origin
    origin = str(cfg.get("origin", "")).strip()
    if not origin:
        add("KAN-MISSING-ORIGIN", "HIGH", "Required 'origin' URL is missing.", "Set origin = 'https://idm.example.com'.")
    else:
        try:
            u = urlparse(origin)
            if u.scheme != "https" or not u.hostname:
                add("KAN-HTTP-ORIGIN", "CRITICAL", f"origin='{origin}' does not use HTTPS (breaks WebAuthn/passkeys and session security).",
                    "Set origin to an https:// URL matching your TLS certificate.")
        except ValueError:
            add("KAN-INVALID-ORIGIN", "HIGH", f"origin='{origin}' is not a valid URL.", "Fix origin URL.")

    # 3. trust_x_forward_for enabled globally or invalid type
    txff = cfg.get("trust_x_forward_for")
    if txff is True:
        add("KAN-TRUST-XFF", "HIGH", "trust_x_forward_for=true trusts spoofable X-Forwarded-For headers from any client.",
            "Use http_client_address_info.x-forward-for with explicit trusted proxy CIDRs instead.")
    elif txff is not None and not isinstance(txff, bool):
        add("KAN-INVALID-TRUST-XFF", "MEDIUM", f"trust_x_forward_for has non-boolean value ({type(txff).__name__}).",
            "Set trust_x_forward_for = false or remove it.")

    # 4. Exposed LDAP listener without TLS
    ldap_bind = str(cfg.get("ldapbindaddress", "")).strip()
    if ldap_bind and _extract_host(ldap_bind) not in LOOPBACK and (not tls_chain or not tls_key):
        add("KAN-LDAP-NO-TLS", "HIGH", f"Non-loopback ldapbindaddress '{ldap_bind}' exposed without TLS.",
            "Bind LDAP to 127.0.0.1 or configure TLS certificates.")

    # 5. Verbose trace/debug log level in production
    log_lvl = str(cfg.get("log_level", "info")).strip().lower()
    if log_lvl in {"trace", "debug"}:
        add("KAN-VERBOSE-LOG", "MEDIUM", f"log_level='{log_lvl}' may expose sensitive auth/token diagnostics in logs.",
            "Set log_level = 'info' or 'warn' in production.")

    # 6. Missing or weak online_backup configuration
    ob = cfg.get("online_backup")
    if not isinstance(ob, dict) or not ob.get("path"):
        add("KAN-NO-BACKUP", "MEDIUM", "No [online_backup] section configured for Kanidm identity database.",
            "Configure [online_backup] with path, schedule, and versions >= 7.")
    else:
        vers = ob.get("versions")
        if not ob.get("schedule") or not isinstance(vers, int) or isinstance(vers, bool) or vers < 7:
            add("KAN-WEAK-BACKUP", "LOW", "[online_backup] is missing schedule or retains < 7 versions.",
                "Set schedule (cron) and versions >= 7 under [online_backup].")

    # 7. Default/placeholder domain
    dom = str(cfg.get("domain", "")).strip().lower()
    if not dom or dom in {"localhost", "example.com", "idm.example.com", "kanidm.local"}:
        add("KAN-PLACEHOLDER-DOMAIN", "LOW", f"domain='{dom}' is empty or uses a placeholder/local domain.",
            "Set domain to your real FQDN (cannot be changed easily after init).")

    return findings


def self_test() -> int:
    insecure = '''
bindaddress = "0.0.0.0:8443"
ldapbindaddress = "0.0.0.0:3636"
origin = "http://idm.example.com"
domain = "idm.example.com"
trust_x_forward_for = true
log_level = "trace"
'''
    hardened = '''
bindaddress = "0.0.0.0:8443"
ldapbindaddress = "127.0.0.1:3636"
tls_chain = "/etc/kanidm/chain.pem"
tls_key = "/etc/kanidm/key.pem"
origin = "https://auth.acme-corp.org"
domain = "auth.acme-corp.org"
trust_x_forward_for = false
log_level = "info"
[online_backup]
path = "/var/backups/kanidm"
schedule = "00 22 * * *"
versions = 7
'''
    f_bad = audit_config(tomllib.loads(insecure))
    f_good = audit_config(tomllib.loads(hardened))
    assert len(f_bad) == 7, f"Expected 7, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    assert _extract_host("::1") == "::1" and _extract_host("[::1]:3636") == "::1"
    print(f"KANIDM SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}, ipv6_check=PASS")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Kanidm server.toml Security Auditor")
    ap.add_argument("config", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    if not args.config:
        ap.error("Provide server.toml path or --self-test")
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
