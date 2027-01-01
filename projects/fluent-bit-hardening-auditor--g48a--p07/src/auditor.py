#!/usr/bin/env python3
"""Offline Fluent Bit auditor (V2): classic .conf + YAML support, prerelease semver, tls.verify, no # truncation."""
import argparse, json, re, sys
from pathlib import Path
try:
    import yaml
except ImportError:
    yaml = None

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
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(rules.values())}},
            "results": results,
        }],
    }


def _ver_key(s: str):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)(?:-([A-Za-z0-9.]+))?", s)
    if not m:
        return None
    pre = m.group(4)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), 0 if pre else 1, pre or "")


def _is_truthy(v) -> bool:
    return str(v).strip().lower() in ("on", "true", "1", "yes")


def _extract_sections(text: str, is_yaml: bool):
    sections = []
    if is_yaml:
        if yaml is None:
            raise ValueError("PyYAML is required to audit YAML Fluent Bit configs")
        doc = yaml.safe_load(text) or {}
        if isinstance(doc, dict):
            if isinstance(doc.get("service"), dict):
                kv = {"_line": 1}
                for k, v in doc["service"].items():
                    kv[str(k).lower()] = (str(v), 1)
                sections.append(("SERVICE", kv))
            outs = doc.get("pipeline", {}).get("outputs", []) if isinstance(doc.get("pipeline"), dict) else []
            for o in outs:
                if isinstance(o, dict):
                    kv = {"_line": 1}
                    for k, v in o.items():
                        kv[str(k).lower()] = (str(v), 1)
                    sections.append(("OUTPUT", kv))
        return sections

    section = ""
    sec_kv = {}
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
            sec_kv[m_kv.group(1).strip().lower()] = (m_kv.group(2).strip(), idx)
    if section:
        sections.append((section.upper(), sec_kv))
    return sections


def audit_config(text: str, filename: str = "") -> list[dict]:
    findings = []
    is_yaml = filename.lower().endswith((".yaml", ".yml")) or bool(re.search(r"^\s*(service|pipeline)\s*:", text, re.MULTILINE))
    sections = _extract_sections(text, is_yaml)

    ver_matches = re.findall(r"fluent-?bit[:\s=v/]+(\d+\.\d+\.\d+(?:-[A-Za-z0-9.]+)?)", text, re.IGNORECASE)
    vuln_ver = False
    ver_str = ""
    if ver_matches:
        ver_str = ver_matches[-1]
        vk = _ver_key(ver_str)
        if vk and (0, 11, 0, 0, "") <= vk < (5, 0, 8, 1, ""):
            vuln_ver = True

    for sec_name, kv in sections:
        if sec_name == "SERVICE":
            sup = kv.get("supervisor", ("", 1))
            if _is_truthy(sup[0]):
                findings.append({
                    "rule_id": "FLB-002", "severity": "HIGH", "cve": "CVE-2026-61674",
                    "title": "Fluent Bit --supervisor fork-respawn mode enabled",
                    "detail": f"Line {sup[1]} enables Supervisor mode, preserving stack canaries across crashes.",
                    "remediation": "Disable Supervisor mode and rely on systemd/Kubernetes restarts.",
                    "line": sup[1],
                })
            http_on = _is_truthy(kv.get("http_server", ("", 1))[0])
            http_listen = kv.get("http_listen", ("0.0.0.0", 1))
            host_norm = http_listen[0].strip().strip("[]")
            if http_on and host_norm in ("0.0.0.0", "::"):
                findings.append({
                    "rule_id": "FLB-004", "severity": "HIGH", "cve": "CWE-284",
                    "title": "Unauthenticated Fluent Bit HTTP monitoring server exposed externally",
                    "detail": f"HTTP_Server On bound to {http_listen[0]} exposes metrics/health externally.",
                    "remediation": "Bind HTTP_Listen to 127.0.0.1 or disable HTTP_Server.",
                    "line": http_listen[1],
                })
        elif sec_name == "OUTPUT":
            if kv.get("name", ("", 1))[0].lower() == "forward":
                has_shared = "shared_key" in kv and kv["shared_key"][0] != ""
                has_empty = "empty_shared_key" in kv and _is_truthy(kv["empty_shared_key"][0])
                tls_val = kv.get("tls", ("off", kv["_line"]))
                tls_verify = kv.get("tls.verify", ("on", kv["_line"]))
                if vuln_ver and (has_shared or has_empty):
                    findings.append({
                        "rule_id": "FLB-001", "severity": "CRITICAL", "cve": "CVE-2026-61674",
                        "title": "Fluent Bit < 5.0.8 out_forward stack buffer overflow (RCE)",
                        "detail": f"Fluent Bit {ver_str} uses out_forward with Shared_Key/Empty_Shared_Key (CVE-2026-61674).",
                        "remediation": "Upgrade to Fluent Bit >= 5.0.8 immediately and enforce mTLS on out_forward.",
                        "line": kv["_line"],
                    })
                if not _is_truthy(tls_val[0]) or not _is_truthy(tls_verify[0]):
                    findings.append({
                        "rule_id": "FLB-003", "severity": "HIGH", "cve": "CVE-2026-61674",
                        "title": "out_forward output lacks verified TLS encryption",
                        "detail": "out_forward has tls Off or tls.verify Off, enabling upstream impersonation.",
                        "remediation": "Set `tls On` and `tls.verify On` with mutual TLS certificates.",
                        "line": tls_val[1],
                    })
                if has_empty:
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
    ap.add_argument("config_file", help="Path to fluent-bit.conf or fluent-bit.yaml")
    grp = ap.add_mutually_exclusive_group()
    grp.add_argument("--json", action="store_true")
    grp.add_argument("--sarif", action="store_true")
    args = ap.parse_args(argv)
    try:
        text = Path(args.config_file).read_text(encoding="utf-8")
        findings = audit_config(text, filename=args.config_file)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"Error auditing '{args.config_file}': {exc}", file=sys.stderr)
        return 1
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
