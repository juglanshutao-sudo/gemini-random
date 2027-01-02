"""Stunnel TLS Wrapper Protocol, Cipher, Cert Verification & Chroot Hardening Auditor."""
from __future__ import annotations
import argparse
import json
import sys


def audit_config(text: str):
    kv = {}
    lines = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";") or line.startswith("["):
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            k = k.strip().lower()
            v = v.strip()
            kv.setdefault(k, []).append(v)
            lines.setdefault(k, lineno)

    findings = []
    def add(rule_id, severity, cwe, msg, fix, key=None):
        findings.append({
            "rule_id": rule_id, "severity": severity, "cwe": cwe,
            "line": lines.get(key, 0), "message": msg, "remediation": fix,
        })

    if "chroot" not in kv:
        add("STUN-001", "HIGH", "CWE-250", "Stunnel chroot jail is not configured", "Set 'chroot = /var/lib/stunnel4'.", "chroot")
    if (kv.get("setuid", ["root"])[-1]).lower() == "root":
        add("STUN-002", "CRITICAL", "CWE-250", "Stunnel runs as root (setuid=root or unset)", "Drop privileges with 'setuid = stunnel4' and 'setgid = stunnel4'.", "setuid")
    sv = (kv.get("sslversion", [""])[-1]).lower()
    svmin = (kv.get("sslversionmin", [""])[-1]).lower()
    if sv == "all" or sv in ("sslv2", "sslv3", "tlsv1", "tlsv1.1") or (not svmin and not sv):
        add("STUN-003", "CRITICAL", "CWE-327", f"Legacy TLS/SSL protocols allowed (sslVersion={sv or 'unset'}, sslVersionMin={svmin or 'unset'})", "Set 'sslVersionMin = TLSv1.2' and disable SSLv2/SSLv3/TLSv1/TLSv1.1.", "sslversion")
    ciphers = " ".join(kv.get("ciphers", [])).upper()
    if not ciphers or "ALL" in ciphers or "RC4" in ciphers or "3DES" in ciphers:
        add("STUN-004", "HIGH", "CWE-327", f"Overly broad or weak cipher string: {ciphers or 'unset'}", "Pin AEAD ciphers (ECDHE+AESGCM/CHACHA20).", "ciphers")
    if (kv.get("verifychain", ["no"])[-1]).lower() != "yes":
        add("STUN-005", "CRITICAL", "CWE-295", "verifyChain is not enabled; peer TLS certificates are unverified (MITM risk)", "Set 'verifyChain = yes' with explicit CAfile.", "verifychain")
    if (kv.get("client", ["no"])[-1]).lower() == "yes":
        ch = kv.get("checkhost", [""])[-1]
        if not ch:
            add("STUN-006", "HIGH", "CWE-297", "Client mode missing checkHost hostname verification", "Set 'checkHost = <expected-server-fqdn>'.", "checkhost")
    if any(a.startswith("0.0.0.0:") or a.startswith(":::") for a in kv.get("accept", [])):
        add("STUN-007", "HIGH", "CWE-668", f"Stunnel accepts plaintext/client connections on 0.0.0.0 ({kv.get('accept')})", "Bind local accept endpoint to 127.0.0.1.", "accept")
    if "cafile" not in kv and "capath" not in kv:
        add("STUN-008", "HIGH", "CWE-295", "No CAfile or CApath trust store specified", "Specify 'CAfile = /etc/ssl/certs/ca-certificates.crt'.", "cafile")
    return findings



def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Stunnel TLS Wrapper Protocol, Cipher, Cert Verification & Chroot Hardening Auditor")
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
