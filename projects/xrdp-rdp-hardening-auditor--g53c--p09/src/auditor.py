"""Offline Static Security Auditor for xrdp xrdp.ini (JSON + SARIF 2.1.0)."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import List, Tuple

def to_sarif(tool_name: str, file_path: str, findings: list) -> dict:
    rules = []
    seen = set()
    results = []
    for f in findings:
        rid = f["rule_id"]
        if rid not in seen:
            seen.add(rid)
            rules.append({
                "id": rid,
                "name": rid,
                "shortDescription": {"text": f["title"]},
                "defaultConfiguration": {"level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning"},
            })
        results.append({
            "ruleId": rid,
            "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": str(file_path)},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0", "rules": rules}},
            "results": results,
        }],
    }


def _parse_ver(v: str) -> Tuple[int, ...]:
    m = re.match(r"^\s*(\d+(?:\.\d+)*)", v)
    if not m:
        raise ValueError(f"Invalid version: {v}")
    parts = [int(x) for x in m.group(1).split(".")]
    while len(parts) < 4:
        parts.append(0)
    return tuple(parts)


def _strip_comment(line: str) -> str:
    for i, ch in enumerate(line):
        if ch in ("#", ";"):
            return line[:i].strip()
    return line.strip()


def audit_config(text: str, version: str = "") -> List[dict]:
    findings = []
    if version:
        v = _parse_ver(version)
        if v <= (0, 10, 5, 0):
            findings.append({
                "rule_id": "XRDP-CVE-2026-32107-33516",
                "severity": "CRITICAL",
                "title": "xrdp <= 0.10.5 privilege escalation & capability OOB read",
                "message": f"xrdp {version} is affected by CVE-2026-32107 and CVE-2026-33516. Upgrade to >= 0.10.6.1.",
                "line": 1,
            })
        elif v <= (0, 10, 6, 0):
            findings.append({
                "rule_id": "XRDP-CVE-2026-42218",
                "severity": "MEDIUM",
                "title": "xrdp <= 0.10.6 login timing user-enumeration side-channel",
                "message": f"xrdp {version} is affected by CVE-2026-42218. Upgrade to >= 0.10.6.1.",
                "line": 1,
            })

    section = ""
    sec_layer = None
    ssl_protos = None
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = _strip_comment(raw)
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip().lower()
            continue
        if "=" not in line:
            continue
        k, val = [x.strip() for x in line.split("=", 1)]
        kl, vl = k.lower(), val.lower()
        if section == "globals":
            if kl == "security_layer":
                sec_layer = (vl, lineno)
            elif kl == "crypt_level" and vl in ("none", "low", "medium"):
                findings.append({
                    "rule_id": "XRDP-WEAK-CRYPT-LEVEL",
                    "severity": "HIGH",
                    "title": f"Weak RDP crypt_level={val}",
                    "message": "Set crypt_level=high in [Globals].",
                    "line": lineno,
                })
            elif kl == "ssl_protocols":
                ssl_protos = (vl, lineno)
                if re.search(r"(?<![a-z0-9.])(sslv2|sslv3|tlsv1(?:\.0|\.1)?)(?![a-z0-9.])", vl):
                    findings.append({
                        "rule_id": "XRDP-LEGACY-TLS",
                        "severity": "HIGH",
                        "title": f"Legacy SSL/TLS protocol enabled ({val})",
                        "message": "Restrict ssl_protocols to TLSv1.2, TLSv1.3.",
                        "line": lineno,
                    })
            elif kl == "allow_channels" and vl in ("true", "1", "yes"):
                findings.append({
                    "rule_id": "XRDP-CHANNELS-OPEN",
                    "severity": "LOW",
                    "title": "All RDP virtual channels enabled globally",
                    "message": "Disable unneeded clipboard/drive redirection channels in [Channels].",
                    "line": lineno,
                })
            elif kl == "port" and vl in ("3389", "tcp://:3389", "0.0.0.0:3389"):
                findings.append({
                    "rule_id": "XRDP-WILDCARD-PORT",
                    "severity": "MEDIUM",
                    "title": "xrdp listening on all interfaces (port 3389)",
                    "message": "Bind port to loopback/VPN interface (e.g. tcp://127.0.0.1:3389).",
                    "line": lineno,
                })
        elif section == "channels" and kl == "rdpdr" and vl in ("true", "1", "yes"):
            findings.append({
                "rule_id": "XRDP-DRIVE-REDIR",
                "severity": "MEDIUM",
                "title": "RDP drive redirection (rdpdr=true) enabled",
                "message": "Disable rdpdr=false unless client filesystem redirection is required.",
                "line": lineno,
            })

    if sec_layer is None or sec_layer[0] != "tls":
        findings.append({
            "rule_id": "XRDP-NON-TLS-LAYER",
            "severity": "HIGH",
            "title": "security_layer is not enforced as tls",
            "message": "Set security_layer=tls in [Globals] to avoid legacy RDP security fallback.",
            "line": sec_layer[1] if sec_layer else 1,
        })
    if ssl_protos is None:
        findings.append({
            "rule_id": "XRDP-NO-SSL-PROTOCOLS",
            "severity": "MEDIUM",
            "title": "ssl_protocols not explicitly restricted in [Globals]",
            "message": "Explicitly set ssl_protocols=TLSv1.2, TLSv1.3.",
            "line": 1,
        })
    return findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="xrdp Hardening Auditor")
    ap.add_argument("config", help="Path to xrdp.ini")
    ap.add_argument("--version", default="", help="Deployed xrdp version (e.g. 0.10.5)")
    ap.add_argument("--format", choices=("json", "sarif"), default="json")
    args = ap.parse_args(argv)
    text = Path(args.config).read_text(encoding="utf-8")
    findings = audit_config(text, args.version)
    if args.format == "sarif":
        print(json.dumps(to_sarif("xrdp-rdp-hardening-auditor", args.config, findings), indent=2))
    else:
        print(json.dumps({"tool": "xrdp-rdp-hardening-auditor", "findings": findings}, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
