"""HashiCorp Nomad nomad.hcl Security Auditor (ACL, TLS/mTLS, raw_exec, gossip encryption, bind_addr)."""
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
                "tool": {"driver": {"name": tool_name, "version": "1.0.0"}},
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
    lines = []
    for line in text.splitlines():
        out = []
        in_q = False
        i = 0
        while i < len(line):
            ch = line[i]
            if ch == '"' and (i == 0 or line[i - 1] != '\\'):
                in_q = not in_q
            if not in_q and (ch == '#' or line[i : i + 2] == '//'):
                break
            out.append(ch)
            i += 1
        lines.append("".join(out))
    return "\n".join(lines)


def _extract_block(text: str, block_name: str) -> str:
    m = re.search(r"\b" + re.escape(block_name) + r"\b[^{]*\{", text)
    if not m:
        return ""
    depth = 1
    i = m.end()
    start = i
    while i < len(text) and depth > 0:
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
        i += 1
    return text[start : i - 1]


def audit_nomad_hcl(text: str) -> list[dict]:
    clean = _strip_comments(text)
    findings: list[dict] = []

    acl_blk = _extract_block(clean, "acl")
    if not re.search(r"\benabled\s*=\s*true\b", acl_blk, re.I):
        findings.append({"rule_id": "NOMAD-ACL-001", "severity": "CRITICAL", "line": 1,
                          "message": "Nomad ACL subsystem is disabled or missing (acl { enabled = true } required)."})

    tls_blk = _extract_block(clean, "tls")
    if not re.search(r"\bhttp\s*=\s*true\b", tls_blk, re.I) or not re.search(r"\brpc\s*=\s*true\b", tls_blk, re.I):
        findings.append({"rule_id": "NOMAD-TLS-001", "severity": "CRITICAL", "line": 1,
                          "message": "Nomad TLS for HTTP and/or RPC is not enabled."})
    if not re.search(r"\bverify_server_hostname\s*=\s*true\b", tls_blk, re.I):
        findings.append({"rule_id": "NOMAD-TLS-002", "severity": "HIGH", "line": 1,
                          "message": "tls.verify_server_hostname is not set to true."})

    if re.search(r'plugin\s+"raw_exec"[\s\S]*?enabled\s*=\s*true', clean, re.I):
        findings.append({"rule_id": "NOMAD-EXEC-001", "severity": "CRITICAL", "line": 1,
                          "message": "raw_exec driver is enabled (allows unsandboxed host command execution)."})

    srv_blk = _extract_block(clean, "server")
    if srv_blk and not re.search(r'\bencrypt\s*=\s*"[^"]{16,}"', srv_blk):
        findings.append({"rule_id": "NOMAD-GOSSIP-001", "severity": "HIGH", "line": 1,
                          "message": "Server gossip encryption key (server.encrypt) is missing or too short."})

    for m in re.finditer(r'\bbind_addr\s*=\s*"([^"]+)"', clean):
        addr = m.group(1).strip().strip("[]")
        try:
            ip = ipaddress.ip_address(addr)
            if ip.is_unspecified:
                findings.append({"rule_id": "NOMAD-NET-001", "severity": "MEDIUM", "line": 1,
                                  "message": f"Wildcard bind_addr '{m.group(1)}' exposes Nomad agent on all interfaces."})
        except ValueError:
            pass

    return findings


def main():
    ap = argparse.ArgumentParser(description="Nomad nomad.hcl Security Auditor")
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
