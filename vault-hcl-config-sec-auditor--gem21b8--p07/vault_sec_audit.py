#!/usr/bin/env python3
"""HashiCorp Vault vault.hcl Security Auditor (Batch 21 P07 — V3 Hardened)."""
import argparse
import json
import re
import sys
from pathlib import Path


def _strip_comments(text: str) -> str:
    lines = []
    for raw in text.splitlines():
        line = re.sub(r'(?<!:)//.*$', '', raw)
        line = line.split("#", 1)[0].strip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def _extract_listeners(clean: str):
    blocks = []
    for m in re.finditer(r'\blistener\s+"[^"]+"\s*\{', clean):
        depth = 1
        idx = m.end()
        while idx < len(clean) and depth > 0:
            if clean[idx] == "{":
                depth += 1
            elif clean[idx] == "}":
                depth -= 1
            idx += 1
        blocks.append(clean[m.end() : idx - 1] if depth == 0 else clean[m.end() :])
    return blocks


def audit_vault_hcl(text: str):
    clean = _strip_comments(text)
    findings = []

    listeners = _extract_listeners(clean)
    if not listeners:
        findings.append({"id": "VLT-008", "severity": "HIGH", "msg": "No listener block found in Vault HCL configuration."})

    for body in listeners:
        if re.search(r'\btls_disable\s*=\s*(true|1|"true"|"1")', body, re.IGNORECASE):
            findings.append({"id": "VLT-001", "severity": "CRITICAL", "msg": "listener tls_disable is enabled; Vault API traffic and tokens travel in plaintext."})
        else:
            if not (re.search(r'\btls_cert_file\s*=', body) and re.search(r'\btls_key_file\s*=', body)):
                findings.append({"id": "VLT-007", "severity": "HIGH", "msg": "TLS-enabled listener misses tls_cert_file or tls_key_file."})

    if re.search(r'\bdisable_mlock\s*=\s*true\b', clean, re.IGNORECASE):
        findings.append({"id": "VLT-002", "severity": "HIGH", "msg": "disable_mlock = true allows Vault memory (unseal keys/secrets) to be swapped to disk."})

    if re.search(r'\braw_storage_endpoint\s*=\s*true\b', clean, re.IGNORECASE):
        findings.append({"id": "VLT-003", "severity": "CRITICAL", "msg": "raw_storage_endpoint = true exposes direct sys/raw storage access."})

    if re.search(r'\bapi_addr\s*=\s*["\']http://', clean, re.IGNORECASE) or re.search(r'\bcluster_addr\s*=\s*["\']http://', clean, re.IGNORECASE):
        findings.append({"id": "VLT-004", "severity": "HIGH", "msg": "api_addr or cluster_addr uses insecure http:// instead of https://."})

    if re.search(r'\btls_min_version\s*=\s*["\'](tls10|tls11)["\']', clean, re.IGNORECASE):
        findings.append({"id": "VLT-005", "severity": "HIGH", "msg": "Deprecated tls_min_version (TLS 1.0/1.1) configured; require tls12 or tls13."})

    if re.search(r'\bui\s*=\s*true\b', clean, re.IGNORECASE) and re.search(r'\baddress\s*=\s*["\'](0\.0\.0\.0|\[::\]):', clean):
        findings.append({"id": "VLT-006", "severity": "MEDIUM", "msg": "Vault Web UI is enabled on wildcard interface 0.0.0.0/[::]; restrict via internal network or reverse proxy."})

    return findings


def self_test():
    bad = """
    ui = true
    disable_mlock = true
    raw_storage_endpoint = true
    api_addr = "http://10.0.0.5:8200"
    listener "tcp" {
      address = "0.0.0.0:8200"
      tls_disable = 1
      tls_min_version = "tls11"
    }
    """
    good = """
    ui = false
    disable_mlock = false
    api_addr = "https://vault.internal:8200"
    cluster_addr = "https://vault.internal:8201"
    listener "tcp" {
      address = "10.0.1.10:8200"
      tls_disable = false
      tls_cert_file = "/etc/vault/server.crt"
      tls_key_file = "/etc/vault/server.key"
      tls_min_version = "tls13"
    }
    """
    missing_cert = 'listener "tcp" { address = "127.0.0.1:8200" tls_disable = false }'
    fb = audit_vault_hcl(bad)
    fg = audit_vault_hcl(good)
    fm = audit_vault_hcl(missing_cert)
    fe = audit_vault_hcl("")
    assert len(fb) == 6, f"Expected 6 bad findings, got {fb}"
    assert len(fg) == 0, f"Expected 0 good findings, got {fg}"
    assert [f["id"] for f in fm] == ["VLT-007"], f"Expected VLT-007, got {fm}"
    assert [f["id"] for f in fe] == ["VLT-008"], f"Expected VLT-008, got {fe}"
    print(json.dumps({"self_test": "PASS", "bad": len(fb), "good": len(fg), "edge_cases": "PASS"}))


def main():
    ap = argparse.ArgumentParser(description="HashiCorp Vault HCL config security auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.print_help()
        sys.exit(2)
    findings = audit_vault_hcl(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps({"file": args.file, "findings": findings}, indent=2, ensure_ascii=False))
    if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
