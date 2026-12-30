"""HashiCorp Nomad nomad.hcl Security Auditor (V2 — block comment & quote-aware parser, all repeated blocks, IPv4-mapped IPv6)."""
from __future__ import annotations

import argparse
import ipaddress
import json
import re
from pathlib import Path


def to_sarif(tool_name: str, findings: list[dict], target_path: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [
            {
                "tool": {"driver": {"name": tool_name, "version": "2.0.0"}},
                "results": [
                    {
                        "ruleId": f["rule_id"],
                        "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
                        "message": {"text": f["message"]},
                        "locations": [
                            {
                                "physicalLocation": {
                                    "artifactLocation": {"uri": target_path},
                                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                                }
                            }
                        ],
                    }
                    for f in findings
                ],
            }
        ],
    }



def _strip_comments(text: str) -> str:
    out = []
    i, n = 0, len(text)
    in_q = False
    while i < n:
        ch = text[i]
        if in_q:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_q = False
            i += 1
            continue
        if ch == '"':
            in_q = True
            out.append(ch)
            i += 1
        elif ch == "#":
            while i < n and text[i] != "\n":
                i += 1
        elif text[i : i + 2] == "//":
            while i < n and text[i] != "\n":
                i += 1
        elif text[i : i + 2] == "/*":
            i += 2
            while i < n and text[i : i + 2] != "*/":
                if text[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _extract_all_blocks(text: str, header_regex: str) -> list[str]:
    blocks: list[str] = []
    for m in re.finditer(header_regex, text):
        i = m.end()
        depth = 1
        in_q = False
        start = i
        while i < len(text) and depth > 0:
            ch = text[i]
            if in_q:
                if ch == "\\":
                    i += 2
                    continue
                if ch == '"':
                    in_q = False
            else:
                if ch == '"':
                    in_q = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
            i += 1
        blocks.append(text[start : i - 1])
    return blocks


def audit_nomad_hcl(text: str) -> list[dict]:
    clean = _strip_comments(text)
    findings: list[dict] = []

    acl_blks = _extract_all_blocks(clean, r"\bacl\s*\{")
    # Effective value: last block wins; must have enabled = true and no block setting enabled = false after
    if not acl_blks or not re.search(r"\benabled\s*=\s*true\b", acl_blks[-1], re.I):
        findings.append({"rule_id": "NOMAD-ACL-001", "severity": "CRITICAL", "line": 1,
                          "message": "Nomad ACL subsystem is disabled or missing (last acl block must set enabled = true)."})

    tls_blks = _extract_all_blocks(clean, r"\btls\s*\{")
    tls_eff = tls_blks[-1] if tls_blks else ""
    if not re.search(r"\bhttp\s*=\s*true\b", tls_eff, re.I) or not re.search(r"\brpc\s*=\s*true\b", tls_eff, re.I):
        findings.append({"rule_id": "NOMAD-TLS-001", "severity": "CRITICAL", "line": 1,
                          "message": "Nomad TLS for HTTP and/or RPC is not enabled."})
    if not re.search(r"\bverify_server_hostname\s*=\s*true\b", tls_eff, re.I):
        findings.append({"rule_id": "NOMAD-TLS-002", "severity": "HIGH", "line": 1,
                          "message": "tls.verify_server_hostname is not set to true."})

    raw_blks = _extract_all_blocks(clean, r'\bplugin\s+"raw_exec"\s*\{')
    raw_enabled = any(re.search(r"\benabled\s*=\s*true\b", b, re.I) for b in raw_blks)
    if raw_enabled or re.search(r'"driver\.raw_exec\.enable"\s*=\s*"?(1|true)"?', clean, re.I):
        findings.append({"rule_id": "NOMAD-EXEC-001", "severity": "CRITICAL", "line": 1,
                          "message": "raw_exec driver is enabled (unsandboxed host command execution risk)."})

    srv_blks = _extract_all_blocks(clean, r"\bserver\s*\{")
    if srv_blks and not re.search(r'\bencrypt\s*=\s*"[A-Za-z0-9+/=]{24,}"', srv_blks[-1]):
        findings.append({"rule_id": "NOMAD-GOSSIP-001", "severity": "HIGH", "line": 1,
                          "message": "Server gossip encryption key (server.encrypt) is missing or weak."})

    for m in re.finditer(r'\bbind_addr\s*=\s*"([^"]+)"', clean):
        addr = m.group(1).strip().strip("[]")
        try:
            ip = ipaddress.ip_address(addr)
            mapped = getattr(ip, "ipv4_mapped", None)
            if ip.is_unspecified or (mapped is not None and mapped.is_unspecified):
                findings.append({"rule_id": "NOMAD-NET-001", "severity": "MEDIUM", "line": 1,
                                  "message": f"Wildcard bind_addr '{m.group(1)}' exposes Nomad agent on all interfaces."})
        except ValueError:
            pass

    return findings


def main():
    ap = argparse.ArgumentParser(description="Nomad nomad.hcl Security Auditor V2")
    ap.add_argument("file")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    args = ap.parse_args()
    findings = audit_nomad_hcl(Path(args.file).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("nomad-security-auditor", findings, args.file), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']}: {f['message']}")


if __name__ == "__main__":
    main()
