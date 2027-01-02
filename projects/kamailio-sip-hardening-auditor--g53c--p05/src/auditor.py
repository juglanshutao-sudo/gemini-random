"""Offline Static Security Auditor for Kamailio kamailio.cfg (JSON + SARIF 2.1.0)."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import List, Tuple

def _sarif_level(sev: str) -> str:
    if sev in ("CRITICAL", "HIGH"):
        return "error"
    if sev == "MEDIUM":
        return "warning"
    return "note"


def to_sarif(tool_name: str, file_path: str, findings: list) -> dict:
    rules = []
    rule_idx = {}
    results = []
    for f in findings:
        rid = f["rule_id"]
        if rid not in rule_idx:
            rule_idx[rid] = len(rules)
            rules.append({
                "id": rid,
                "name": rid,
                "shortDescription": {"text": f["title"]},
                "defaultConfiguration": {"level": _sarif_level(f["severity"])},
            })
        results.append({
            "ruleId": rid,
            "ruleIndex": rule_idx[rid],
            "level": _sarif_level(f["severity"]),
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": str(file_path).replace("\\", "/")},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.1.0", "rules": rules}},
            "results": results,
        }],
    }


def _parse_ver(v: str) -> Tuple[int, int, int, int]:
    m = re.fullmatch(r"\s*(\d+)\.(\d+)(?:\.(\d+))?(?:-(?:rc|pre|alpha|beta)\d*)?\s*", v, re.I)
    if not m:
        raise ValueError(f"Invalid version: {v}")
    is_pre = 0 if "-" in v else 1
    return int(m.group(1)), int(m.group(2)), int(m.group(3) or 0), is_pre


def _strip_block_comments(text: str) -> str:
    return re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)


def _strip_comment(line: str) -> str:
    in_q = None
    out = []
    i = 0
    while i < len(line):
        ch = line[i]
        if in_q:
            out.append(ch)
            if ch == "\\" and i + 1 < len(line):
                out.append(line[i + 1])
                i += 2
                continue
            if ch == in_q:
                in_q = None
        else:
            if ch in ("'", '"'):
                in_q = ch
                out.append(ch)
            elif ch == "#" or (ch == "/" and i + 1 < len(line) and line[i + 1] == "/"):
                break
            else:
                out.append(ch)
        i += 1
    return "".join(out).strip()


def audit_config(text: str, version: str = "") -> List[dict]:
    findings = []
    if version:
        v = _parse_ver(version)
        if (6, 1, 0, 0) <= v < (6, 1, 7, 1):
            findings.append({
                "rule_id": "KAM-CVE-2026-159624",
                "severity": "CRITICAL",
                "title": "Kamailio 6.1.0-6.1.6 auth module SHA-512 stack buffer overflow",
                "message": f"Kamailio {version} is vulnerable to CVE-2026-159624. Upgrade to >= 6.1.7.",
                "line": 1,
            })
        if v < (6, 0, 8, 1) or ((6, 1, 0, 0) <= v < (6, 1, 4, 1)):
            findings.append({
                "rule_id": "KAM-CVE-2026-108822",
                "severity": "HIGH",
                "title": "Kamailio sipt module buffer overflow (CVE-2026-108822)",
                "message": f"Kamailio {version} is vulnerable to CVE-2026-108822. Upgrade to >= 6.0.8 / 6.1.4.",
                "line": 1,
            })

    cleaned_text = _strip_block_comments(text)
    tls_enabled = False
    pike_loaded = False
    tcp_max_val = None
    disable_tcp_no_line = None

    for lineno, raw in enumerate(cleaned_text.splitlines(), 1):
        line = _strip_comment(raw)
        if not line:
            continue
        low = line.lower()
        m_tls = re.search(r"\benable_tls\s*=\s*(yes|1|true|no|0|false)\b", low)
        if m_tls:
            tls_enabled = m_tls.group(1) in ("yes", "1", "true")
        m_tmx = re.search(r"\btcp_max_connections\s*=\s*(\d+)", low)
        if m_tmx:
            tcp_max_val = int(m_tmx.group(1))
        if re.search(r'''loadmodule\s+['"]?(?:[^\s'"]*/)?pike(?:\.so)?['"]?''', low):
            pike_loaded = True
        if re.search(r'''loadmodule\s+['"]?(?:[^\s'"]*/)?sipt(?:\.so)?['"]?''', low):
            findings.append({
                "rule_id": "KAM-SIPT-MODULE",
                "severity": "HIGH",
                "title": "Unneeded sipt SS7 module loaded (CVE-2026-108822 attack surface)",
                "message": "Disable sipt.so unless SS7 ISUP parsing is explicitly required.",
                "line": lineno,
            })
        if re.search(r"""\blisten\s*=\s*['"]?(?:(?:udp|tcp|tls|ws|wss):)?\s*(?:0\.0\.0\.0|\[::\]|\*)(?::\d+)?['"]?""", low):
            findings.append({
                "rule_id": "KAM-WILDCARD-LISTEN",
                "severity": "HIGH",
                "title": "Wildcard SIP listener (0.0.0.0 / [::] / *)",
                "message": "Bind SIP listeners to explicit interface IPs and prefer TLS.",
                "line": lineno,
            })
        if re.search(r"\bauto_aliases\s*=\s*(yes|1|true)\b", low):
            findings.append({
                "rule_id": "KAM-AUTO-ALIASES",
                "severity": "MEDIUM",
                "title": "auto_aliases enabled (DNS spoofing risk)",
                "message": "Set auto_aliases=no and declare explicit alias= hostnames.",
                "line": lineno,
            })
        if re.search(r"\bdisable_tcp\s*=\s*(no|0|false)\b", low):
            disable_tcp_no_line = lineno

    if disable_tcp_no_line is not None and (tcp_max_val is None or tcp_max_val <= 0):
        findings.append({
            "rule_id": "KAM-TCP-UNBOUNDED",
            "severity": "MEDIUM",
            "title": "TCP enabled without positive tcp_max_connections limit",
            "message": "Configure tcp_max_connections > 0 to mitigate connection exhaustion.",
            "line": disable_tcp_no_line,
        })
    if not tls_enabled:
        findings.append({
            "rule_id": "KAM-TLS-DISABLED",
            "severity": "HIGH",
            "title": "SIP TLS transport is not enabled (enable_tls=yes missing)",
            "message": "Enable TLS (enable_tls=yes) to protect SIP credentials and signaling.",
            "line": 1,
        })
    if not pike_loaded:
        findings.append({
            "rule_id": "KAM-NO-PIKE-RATELIMIT",
            "severity": "MEDIUM",
            "title": "Pike flood-protection module not loaded",
            "message": "Load pike.so to rate-limit unauthenticated SIP floods.",
            "line": 1,
        })
    return findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Kamailio SIP Hardening Auditor")
    ap.add_argument("config", help="Path to kamailio.cfg")
    ap.add_argument("--version", default="")
    ap.add_argument("--format", choices=("json", "sarif"), default="json")
    args = ap.parse_args(argv)
    text = Path(args.config).read_text(encoding="utf-8")
    findings = audit_config(text, args.version)
    if args.format == "sarif":
        print(json.dumps(to_sarif("kamailio-sip-hardening-auditor", args.config, findings), indent=2))
    else:
        print(json.dumps({"tool": "kamailio-sip-hardening-auditor", "findings": findings}, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
