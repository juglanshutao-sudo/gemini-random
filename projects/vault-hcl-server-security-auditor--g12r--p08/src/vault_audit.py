"""Offline HashiCorp Vault / OpenBao vault.hcl Security Auditor CLI."""
import argparse
import json
import re
import sys
from pathlib import Path


def _strip_comments(text):
    # Remove /* ... */ and line comments (# or //) outside quotes
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    out = []
    for line in text.splitlines():
        in_q = False
        buf = []
        i = 0
        while i < len(line):
            ch = line[i]
            if ch == '"' and (i == 0 or line[i - 1] != "\\"):
                in_q = not in_q
            if not in_q:
                if ch == "#":
                    break
                if ch == "/" and i + 1 < len(line) and line[i + 1] == "/":
                    break
            buf.append(ch)
            i += 1
        out.append("".join(buf))
    return "\n".join(out)


def audit_vault_hcl_text(text):
    findings = []
    clean = _strip_comments(text)

    # VLT001: tls_disable = 1 / true
    if re.search(r'\btls_disable\s*=\s*(?:1|"1"|true|"true")', clean, re.IGNORECASE):
        findings.append({
            "rule": "VLT001",
            "severity": "CRITICAL",
            "message": "listener sets tls_disable = true/1; Vault API tokens and secrets travel in plaintext.",
        })

    # VLT002: tls_min_version < tls12
    m_tls = re.search(r'\btls_min_version\s*=\s*"([^"]+)"', clean, re.IGNORECASE)
    if m_tls and m_tls.group(1).lower() in ("tls10", "tls11"):
        findings.append({
            "rule": "VLT002",
            "severity": "HIGH",
            "message": f"tls_min_version = '{m_tls.group(1)}' allows deprecated TLS 1.0/1.1; require 'tls12' or 'tls13'.",
        })

    # VLT003: disable_mlock = true (secrets may swap to disk)
    if re.search(r'\bdisable_mlock\s*=\s*(?:true|"true"|1)', clean, re.IGNORECASE):
        findings.append({
            "rule": "VLT003",
            "severity": "MEDIUM",
            "message": "disable_mlock = true allows Vault memory (unseal keys/secrets) to be swapped to disk.",
        })

    # VLT004: raw_storage_endpoint = true
    if re.search(r'\braw_storage_endpoint\s*=\s*(?:true|"true"|1)', clean, re.IGNORECASE):
        findings.append({
            "rule": "VLT004",
            "severity": "CRITICAL",
            "message": "raw_storage_endpoint = true exposes sys/raw allowing direct modification of Vault's encrypted storage.",
        })

    # VLT005: non-production storage backend (inmem / file)
    m_st = re.search(r'\bstorage\s+"([^"]+)"', clean, re.IGNORECASE)
    if m_st and m_st.group(1).lower() in ("inmem", "file"):
        findings.append({
            "rule": "VLT005",
            "severity": "HIGH",
            "message": f'storage "{m_st.group(1)}" lacks HA and production durability; prefer "raft" (integrated storage).',
        })

    # VLT006: tls_require_and_verify_client_cert absent when listener exists
    if re.search(r'\blistener\s+"tcp"', clean) and not re.search(r'\btls_cert_file\s*=', clean) and not re.search(r'\btls_disable\s*=\s*(?:1|"1"|true|"true")', clean, re.IGNORECASE):
        findings.append({
            "rule": "VLT006",
            "severity": "HIGH",
            "message": 'listener "tcp" missing tls_cert_file configuration.',
        })

    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description="HashiCorp Vault vault.hcl Security Auditor")
    parser.add_argument("file")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    findings = audit_vault_hcl_text(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']}: {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
