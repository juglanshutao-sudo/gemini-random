#!/usr/bin/env python3
"""Postfix main.cf Mail Transfer Agent (MTA) Security Auditor (V3).
Rules:
  PFX-001: Open relay via mynetworks containing 0.0.0.0/0, ::/0, [::]/0 or prefixlen == 0
  PFX-002: Missing exact 'reject_unauth_destination' token or unconditional 'permit' preceding it
  PFX-003: Disabled inbound TLS (smtpd_tls_security_level not in may/encrypt/dane/dane-only/fingerprint/verify/secure)
  PFX-004: Deprecated TLS protocols (SSLv2/SSLv3/TLSv1/TLSv1.1, >=TLSv1.0/1.1, or empty value)
  PFX-005: VRFY user enumeration enabled (disable_vrfy_command != yes)
  PFX-006: SASL auth enabled without smtpd_tls_auth_only = yes
"""
import argparse, ipaddress, json, re, sys
from pathlib import Path

VALID_TLS_LEVELS = {"may", "encrypt", "dane", "dane-only", "fingerprint", "verify", "secure"}

def parse_maincf(text: str) -> dict[str, tuple[int, str]]:
    cfg = {}
    cur_k = None
    for lineno, raw in enumerate(text.splitlines(), 1):
        clean = re.sub(r"(?:^|\s)#.*$", "", raw).rstrip()
        if not clean.strip():
            continue
        if raw[0].isspace() and cur_k is not None:
            ln, prev = cfg[cur_k]
            cfg[cur_k] = (ln, prev + " " + clean.strip())
            continue
        if "=" in clean:
            k, v = clean.split("=", 1)
            cur_k = k.strip().lower()
            cfg[cur_k] = (lineno, v.strip())
    return cfg

def _is_open_cidr(tok: str) -> bool:
    t = tok.strip().strip(",")
    m = re.fullmatch(r"\[([^\]]+)\](/\d+)?", t)
    if m:
        t = m.group(1) + (m.group(2) or "")
    try:
        net = ipaddress.ip_network(t, strict=False)
        return net.prefixlen == 0
    except ValueError:
        return False

def audit_postfix(text: str) -> list[dict]:
    cfg = parse_maincf(text)
    findings = []

    if "mynetworks" in cfg:
        ln, val = cfg["mynetworks"]
        toks = [t for t in re.split(r"[\s,]+", val) if t]
        if any(_is_open_cidr(t) for t in toks):
            findings.append({"rule": "PFX-001", "severity": "CRITICAL", "line": ln, "message": "Open relay: mynetworks includes /0 global CIDR."})

    # PFX-002: tokenized check & unconditional permit ordering
    relay_toks = [t.lower() for t in re.split(r"[\s,]+", cfg.get("smtpd_relay_restrictions", (0, ""))[1]) if t]
    recip_toks = [t.lower() for t in re.split(r"[\s,]+", cfg.get("smtpd_recipient_restrictions", (0, ""))[1]) if t]
    def _has_safe_reject(toks):
        if "reject_unauth_destination" not in toks:
            return False
        idx_r = toks.index("reject_unauth_destination")
        return "permit" not in toks[:idx_r]
    if not (_has_safe_reject(relay_toks) or _has_safe_reject(recip_toks)):
        findings.append({"rule": "PFX-002", "severity": "CRITICAL", "line": 0, "message": "Missing effective 'reject_unauth_destination' (or bypassed by earlier unconditional 'permit')."})

    tls_ln, tls_lvl = cfg.get("smtpd_tls_security_level", (0, "none"))
    if tls_lvl.lower() not in VALID_TLS_LEVELS:
        findings.append({"rule": "PFX-003", "severity": "HIGH", "line": tls_ln, "message": f"smtpd_tls_security_level is '{tls_lvl}'; require 'may', 'encrypt', or 'dane'."})

    if "smtpd_tls_protocols" in cfg:
        ln, val = cfg["smtpd_tls_protocols"]
        toks = [t.strip() for t in re.split(r"[\s,]+", val) if t.strip()]
        if not toks:
            findings.append({"rule": "PFX-004", "severity": "MEDIUM", "line": ln, "message": "smtpd_tls_protocols is explicitly empty; require '>=TLSv1.2'."})
        else:
            bad = []
            for t in toks:
                if t.startswith("!"):
                    continue
                if t.startswith(">="):
                    ver = t[2:].strip()
                    if re.fullmatch(r"(?:SSLv[23]|TLSv1(?:\.0|\.1)?)", ver, re.I):
                        bad.append(t)
                elif re.fullmatch(r"(?:SSLv[23]|TLSv1(?:\.0|\.1)?)", t, re.I):
                    bad.append(t)
            if bad:
                findings.append({"rule": "PFX-004", "severity": "HIGH", "line": ln, "message": f"Deprecated TLS protocols allowed: {', '.join(bad)}."})
    else:
        findings.append({"rule": "PFX-004", "severity": "MEDIUM", "line": 0, "message": "Missing explicit smtpd_tls_protocols."})

    vln, vval = cfg.get("disable_vrfy_command", (0, "no"))
    if vval.lower() != "yes":
        findings.append({"rule": "PFX-005", "severity": "MEDIUM", "line": vln, "message": "disable_vrfy_command is not 'yes'; SMTP VRFY permits user enumeration."})

    if cfg.get("smtpd_sasl_auth_enable", (0, "no"))[1].lower() == "yes":
        aln, aval = cfg.get("smtpd_tls_auth_only", (0, "no"))
        if aval.lower() != "yes":
            findings.append({"rule": "PFX-006", "severity": "HIGH", "line": aln, "message": "smtpd_sasl_auth_enable=yes without smtpd_tls_auth_only=yes exposes credentials in cleartext."})
    return findings

def self_test():
    bad = """
mynetworks = 127.0.0.0/8, [::]/0
smtpd_relay_restrictions = permit, reject_unauth_destination
smtpd_tls_security_level = none
smtpd_tls_protocols = >=TLSv1.0
disable_vrfy_command = no
smtpd_sasl_auth_enable = yes
smtpd_tls_auth_only = no
"""
    f_bad = audit_postfix(bad)
    rules = {f["rule"] for f in f_bad}
    assert rules == {"PFX-001", "PFX-002", "PFX-003", "PFX-004", "PFX-005", "PFX-006"}, f"Missing rules: {rules}"

    good = """
mynetworks = 127.0.0.0/8 [::1]/128
smtpd_relay_restrictions = permit_mynetworks,
    permit_sasl_authenticated,
    reject_unauth_destination
smtpd_tls_security_level = dane
smtpd_tls_protocols = >=TLSv1.2
disable_vrfy_command = yes
smtpd_sasl_auth_enable = yes
smtpd_tls_auth_only = yes
"""
    f_good = audit_postfix(good)
    assert f_good == [], f"Expected 0 findings on hardened main.cf, got {f_good}"
    print(json.dumps({"status": "PASS", "bad_findings": len(f_bad), "good_findings": 0}, indent=2))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.config:
        ap.error("Provide Postfix main.cf path or --self-test")
    findings = audit_postfix(Path(args.config).read_text(encoding="utf-8"))
    print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0)

if __name__ == "__main__":
    main()
