"""Pure-FTPd Server Configuration & Mandatory FTPS/Chroot Hardening Auditor."""
from __future__ import annotations
import argparse
import json
import sys


def audit_config(text: str):
    kv = {}
    lines = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) == 2:
            k = parts[0].lower()
            kv[k] = parts[1].strip()
            lines[k] = lineno

    findings = []
    def add(rule_id, severity, cwe, msg, fix, key=None):
        findings.append({
            "rule_id": rule_id, "severity": severity, "cwe": cwe,
            "line": lines.get(key, 0), "message": msg, "remediation": fix,
        })

    if kv.get("tls", "0") != "2":
        add("PURE-001", "CRITICAL", "CWE-319", f"TLS={kv.get('tls', 'unset')} allows plaintext FTP credentials", "Set 'TLS 2' to enforce mandatory FTPS on control and data channels.", "tls")
    if kv.get("noanonymous", "no").lower() != "yes":
        add("PURE-002", "HIGH", "CWE-287", "Anonymous FTP login is permitted", "Set 'NoAnonymous yes' unless public read-only mirrors are explicitly required.", "noanonymous")
    if kv.get("chrooteveryone", "no").lower() != "yes":
        add("PURE-003", "HIGH", "CWE-22", "ChrootEveryone is disabled; users may browse outside home directories", "Set 'ChrootEveryone yes' to jail all FTP sessions.", "chrooteveryone")
    if kv.get("anonymouscantupload", "no").lower() != "yes":
        add("PURE-004", "CRITICAL", "CWE-434", "Anonymous uploads are not blocked", "Set 'AnonymousCantUpload yes' to block unauthenticated file writes.", "anonymouscantupload")
    ciphers = kv.get("tlsciphersuite", "")
    if any(bad in ciphers.upper() for bad in ("SSLV2", "SSLV3", "RC4", "DES", "NULL", "MD5")):
        add("PURE-005", "HIGH", "CWE-327", f"Weak legacy cipher tokens found in TLSCipherSuite: {ciphers}", "Restrict TLSCipherSuite to modern AEAD suites (ECDHE+AESGCM/CHACHA20).", "tlsciphersuite")
    try:
        min_uid = int(kv.get("minuid", "0"))
    except ValueError:
        min_uid = 0
    if min_uid < 1000:
        add("PURE-006", "HIGH", "CWE-250", f"MinUID={min_uid} permits system/root UIDs to authenticate", "Set 'MinUID 1000' to exclude root and system service accounts.", "minuid")
    if kv.get("dontresolve", "no").lower() != "yes":
        add("PURE-007", "LOW", "CWE-400", "Reverse DNS lookup on every connection increases login latency/DoS risk", "Set 'DontResolve yes'.", "dontresolve")
    try:
        max_ip = int(kv.get("maxclientsperip", "999"))
    except ValueError:
        max_ip = 999
    if max_ip > 10:
        add("PURE-008", "MEDIUM", "CWE-770", f"MaxClientsPerIP={max_ip} is overly permissive against connection floods", "Cap 'MaxClientsPerIP 4' to '8'.", "maxclientsperip")
    if "passiveportrange" not in kv:
        add("PURE-009", "MEDIUM", "CWE-200", "PassivePortRange is unset, preventing tight firewall egress rules", "Define an explicit narrow PassivePortRange (e.g., 30000 30500).", "passiveportrange")
    return findings



def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Pure-FTPd Server Configuration & Mandatory FTPS/Chroot Hardening Auditor")
    ap.add_argument("config_path", help="Path to config file to audit")
    ap.add_argument("--json", action="store_true", dest="as_json", help="Output findings as JSON")
    ap.add_argument("--strict", action="store_true", help="Return exit code 2 if any finding is detected")
    args = ap.parse_args(argv)

    with open(args.config_path, "r", encoding="utf-8") as f:
        findings = audit_config(f.read())

    if args.as_json:
        print(json.dumps({"file": args.config_path, "count": len(findings), "findings": findings}, indent=2))
    else:
        print(f"Audited {args.config_path}: {len(findings)} finding(s)")
        for item in findings:
            print(f"  [{item['severity']}] {item['rule_id']} ({item['cwe']}) L{item['line']}: {item['message']}")
            print(f"     Fix: {item['remediation']}")
    return 2 if (args.strict and findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
