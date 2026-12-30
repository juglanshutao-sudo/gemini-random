#!/usr/bin/env python3
"""OpenLDAP slapd.conf Security Configuration Auditor."""
import argparse, json, re, sys
from dataclasses import asdict, dataclass
from typing import List

HASH_PREFIXES = ("{SSHA}", "{SSHA256}", "{SSHA512}", "{ARGON2}", "{PBKDF2}")

@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str
    remediation: str

def preprocess(text: str):
    out = []
    cur = ""
    cur_ln = 0
    for idx, raw in enumerate(text.splitlines(), 1):
        if raw.lstrip().startswith("#") or not raw.strip():
            continue
        if raw[0].isspace() and cur:
            cur += " " + raw.strip()
        else:
            if cur:
                out.append((cur_ln, cur))
            cur = raw.strip()
            cur_ln = idx
    if cur:
        out.append((cur_ln, cur))
    return out

def audit_slapd(text: str) -> List[Finding]:
    findings: List[Finding] = []
    has_tls_cert = False
    has_tls_req = False
    for ln, stmt in preprocess(text):
        parts = stmt.split(None, 1)
        key = parts[0].lower()
        val = parts[1].strip() if len(parts) > 1 else ""
        if key == "rootpw":
            v_clean = val.strip('"').strip("'")
            if not any(v_clean.upper().startswith(p) for p in HASH_PREFIXES):
                findings.append(Finding("LDAP-001", "CRITICAL", ln, "Cleartext or weak/legacy rootpw configured in slapd.conf.", "Hash rootpw using slappasswd -h '{SSHA}' or '{ARGON2}'."))
        elif key == "tlscertificatefile":
            has_tls_cert = True
        elif key == "security":
            vlow = val.lower()
            has_simple_zero = bool(re.search(r"\bsimple_bind\s*=\s*0\b", vlow))
            if has_simple_zero:
                findings.append(Finding("LDAP-005", "HIGH", ln, "security simple_bind=0 allows cleartext LDAP binds.", "Enforce security tls=1 simple_bind=128."))
            else:
                ssf_match = re.search(r"\bssf\s*=\s*(\d+)", vlow)
                strong_ssf = bool(ssf_match and int(ssf_match.group(1)) >= 112)
                if re.search(r"\btls\s*=\s*[1-9]\d*", vlow) or strong_ssf:
                    has_tls_req = True
        elif key == "tlsverifyclient" and val.lower() == "never":
            findings.append(Finding("LDAP-004", "MEDIUM", ln, "TLSVerifyClient is set to 'never'.", "Set TLSVerifyClient demand or try for mutual TLS."))
        elif key == "access":
            vlow = val.lower()
            if re.search(r"\bby\s+(\*|anonymous)\s+(write|manage)\b", vlow):
                findings.append(Finding("LDAP-002", "CRITICAL", ln, f"Overly permissive ACL grants anonymous/world write: '{stmt[:80]}'.", "Restrict write/manage ACLs to authenticated admin DNs."))
            elif re.search(r"\bto\s+\*(?:\s|$).*\bby\s+(\*|anonymous)\s+read\b", vlow):
                findings.append(Finding("LDAP-003", "HIGH", ln, "Global ACL grants anonymous/world read access to all entries.", "Replace 'by */anonymous read' with 'by users read' and 'by * auth'."))
        elif key == "allow" and "bind_v2" in val.lower():
            findings.append(Finding("LDAP-006", "MEDIUM", ln, "Legacy LDAPv2 protocol enabled (allow bind_v2).", "Remove bind_v2 and enforce LDAPv3 with TLS."))

    if not has_tls_cert:
        findings.append(Finding("LDAP-007", "HIGH", 1, "No TLSCertificateFile directive found in slapd.conf.", "Configure TLSCertificateFile, TLSCertificateKeyFile, and TLSCACertificateFile."))
    if not has_tls_req:
        findings.append(Finding("LDAP-008", "HIGH", 1, "No mandatory TLS security strength factor (security tls=1 / ssf>=112) enforced.", "Add 'security tls=1 ssf=128' to require encrypted connections."))
    return findings

def run_self_test() -> int:
    hardened = """
TLSCACertificateFile /etc/ldap/certs/ca.crt
TLSCertificateFile /etc/ldap/certs/server.crt
TLSCertificateKeyFile /etc/ldap/certs/server.key
TLSVerifyClient try
security tls=1 ssf=112
rootpw {SSHA}5en6G6MezRroT3XKqkdPOmY/BfQ=
access to attrs=userPassword
    by self write
    by anonymous auth
    by * none
access to *
    by users read
    by * none
"""
    vuln = """
allow bind_v2
TLSVerifyClient never
security tls=1 simple_bind=0
rootpw {CRYPT}ab1234567890
access to *
    by dn.exact="cn=admin,dc=example,dc=org" write
    by anonymous read
access to attrs=mail
    by anonymous write
"""
    f1 = audit_slapd(hardened)
    assert len(f1) == 0, f"Hardened failed: {f1}"
    f2 = audit_slapd(vuln)
    ids = {f.rule_id for f in f2}
    assert {"LDAP-001", "LDAP-002", "LDAP-003", "LDAP-004", "LDAP-005", "LDAP-006", "LDAP-007", "LDAP-008"}.issubset(ids), f"Missing: {ids}"
    print("SELF-TEST PASSED: 2/2 OpenLDAP slapd.conf security audit suites verified (incl. anonymous ACLs, simple_bind=0, legacy {CRYPT}).")
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    text = open(args.file, encoding="utf-8").read() if args.file else sys.stdin.read()
    res = audit_slapd(text)
    if args.json:
        print(json.dumps([asdict(x) for x in res], indent=2, ensure_ascii=False))
    else:
        for f in res:
            print(f"[{f.severity}] {f.rule_id} (L{f.line}): {f.message}")
    sys.exit(1 if any(f.severity in ("CRITICAL", "HIGH") for f in res) else 0)

if __name__ == "__main__":
    main()
