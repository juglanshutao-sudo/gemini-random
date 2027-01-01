#!/usr/bin/env python3
"""Offline Fluent Bit configuration hardening auditor targeting CVE-2026-61674 (GHSA-jrp8-r9hx-gf73)."""
import argparse, json, re, sys
from pathlib import Path

def to_sarif(tool_name: str, target: str, findings: list[dict]) -> dict:
    rules = {}
    results = []
    sev_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules:
            rules[rid] = {
                "id": rid,
                "name": f["title"],
                "shortDescription": {"text": f["title"]},
                "help": {"text": f["remediation"]},
                "properties": {"cve": f.get("cve", "")},
            }
        results.append({
            "ruleId": rid,
            "level": sev_map.get(f["severity"], "warning"),
            "message": {"text": f["detail"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": target},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0", "rules": list(rules.values())}},
            "results": results,
        }],
    }


def _parse_ver(s: str):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", s)
    return tuple(int(x) for x in m.groups()) if m else None


def audit_config(text: str) -> list[dict]:
    findings = []
    section = ""
    sec_kv = {}
    sections = []

    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m_sec = re.match(r"^\[([A-Za-z0-9_]+)\]$", line)
        if m_sec:
            if section:
                sections.append((section.upper(), sec_kv))
            section = m_sec.group(1)
            sec_kv = {"_line": idx}
            continue
        m_kv = re.match(r"^([A-Za-z0-9_.-]+)\s+(.+)$", line)
        if m_kv:
            k = m_kv.group(1).strip().lower()
            v = m_kv.group(2).strip().split("#")[0].strip()
            sec_kv[k] = (v, idx)
    if section:
        sections.append((section.upper(), sec_kv))

    # Version check in comments or service metadata
    ver_m = re.search(r"fluent-?bit[:\s=v]+(\d+\.\d+\.\d+)", text, re.IGNORECASE)
    vuln_ver = False
    ver_str = ""
    if ver_m:
        ver_str = ver_m.group(1)
        vt = _parse_ver(ver_str)
        if vt and (0, 11, 0) <= vt <= (5, 0, 7):
            vuln_ver = True

    for sec_name, kv in sections:
        if sec_name == "SERVICE":
            sup = kv.get("supervisor", ("", 1))
            if sup[0].lower() in ("on", "true", "1"):
                findings.append({
                    "rule_id": "FLB-002", "severity": "HIGH", "cve": "CVE-2026-61674",
                    "title": "Fluent Bit --supervisor fork-respawn mode enabled",
                    "detail": f"Line {sup[1]} enables Supervisor mode, preserving stack canaries across crashes.",
                    "remediation": "Disable Supervisor mode and rely on systemd/Kubernetes restarts.",
                    "line": sup[1],
                })
            http_on = kv.get("http_server", ("", 1))[0].lower() in ("on", "true", "1")
            http_listen = kv.get("http_listen", ("0.0.0.0", 1))
            if http_on and http_listen[0] in ("0.0.0.0", "::"):
                findings.append({
                    "rule_id": "FLB-004", "severity": "HIGH", "cve": "CWE-284",
                    "title": "Unauthenticated Fluent Bit HTTP monitoring server exposed on 0.0.0.0",
                    "detail": f"HTTP_Server On bound to {http_listen[0]} exposes metrics/health externally.",
                    "remediation": "Bind HTTP_Listen to 127.0.0.1 or disable HTTP_Server.",
                    "line": http_listen[1],
                })
        elif sec_name == "OUTPUT":
            name_val = kv.get("name", ("", 1))[0].lower()
            if name_val == "forward":
                has_key = "shared_key" in kv or "empty_shared_key" in kv
                tls_val = kv.get("tls", ("off", kv["_line"]))
                if vuln_ver and has_key:
                    findings.append({
                        "rule_id": "FLB-001", "severity": "CRITICAL", "cve": "CVE-2026-61674",
                        "title": "Fluent Bit <= 5.0.7 out_forward stack buffer overflow (RCE)",
                        "detail": f"Fluent Bit {ver_str} uses out_forward with Shared_Key/Empty_Shared_Key (CVE-2026-61674).",
                        "remediation": "Upgrade to Fluent Bit >= 5.0.8 immediately and enforce mTLS on out_forward.",
                        "line": kv["_line"],
                    })
                if tls_val[0].lower() not in ("on", "true", "1"):
                    findings.append({
                        "rule_id": "FLB-003", "severity": "HIGH", "cve": "CVE-2026-61674",
                        "title": "out_forward output lacks TLS encryption",
                        "detail": "out_forward transmits logs without TLS, enabling upstream impersonation.",
                        "remediation": "Set `tls On` and `tls.verify On` with mutual TLS certificates.",
                        "line": tls_val[1],
                    })
                if "empty_shared_key" in kv and kv["empty_shared_key"][0].lower() in ("true", "on", "1"):
                    findings.append({
                        "rule_id": "FLB-005", "severity": "MEDIUM", "cve": "CWE-287",
                        "title": "Empty_Shared_Key enabled on out_forward",
                        "detail": "Empty_Shared_Key weakens forward handshake authentication.",
                        "remediation": "Use a strong rotated Shared_Key over mTLS.",
                        "line": kv["empty_shared_key"][1],
                    })
    return findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Fluent Bit Offline Hardening Auditor (CVE-2026-61674)")
    ap.add_argument("config_file", help="Path to fluent-bit.conf")
    grp = ap.add_mutually_exclusive_group()
    grp.add_argument("--json", action="store_true")
    grp.add_argument("--sarif", action="store_true")
    args = ap.parse_args(argv)
    try:
        text = Path(args.config_file).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error reading '{args.config_file}': {exc}", file=sys.stderr)
        return 1
    findings = audit_config(text)
    if args.sarif:
        print(json.dumps(to_sarif("fluent-bit-auditor", args.config_file, findings), indent=2))
    elif args.json:
        print(json.dumps({"tool": "fluent-bit-auditor", "target": args.config_file, "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (L{f['line']}): {f['title']}")
    return 2 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
