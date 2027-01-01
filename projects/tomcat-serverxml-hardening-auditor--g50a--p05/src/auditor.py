"""Offline Apache Tomcat server.xml Hardening Auditor (CVE-2026-136824 / CVE-2026-101296 / CVE-2026-103119)."""

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def parse_version(raw: str):
    """Parse semver with prerelease flag: (major, minor, patch, is_prerelease)."""
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?(?:[-_]([A-Za-z0-9.]+))?", raw.strip())
    if not m:
        return None
    maj, mn = int(m.group(1)), int(m.group(2))
    pat = int(m.group(3)) if m.group(3) is not None else 0
    is_pre = bool(m.group(4))
    return (maj, mn, pat, is_pre)


def ver_lt(v, target: tuple[int, int, int]) -> bool:
    """True if v < target; prerelease on exact target (e.g., 3.5.4-rc1) counts as < 3.5.4."""
    maj, mn, pat, is_pre = v
    core = (maj, mn, pat)
    if core < target:
        return True
    if core == target and is_pre:
        return True
    return False


def strip_inline_comment(line: str, markers: str = "#;") -> str:
    in_sq = False
    in_dq = False
    out = []
    for ch in line:
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
        elif ch in markers and not in_sq and not in_dq:
            break
        out.append(ch)
    return "".join(out).strip()


def unquote(val: str) -> str:
    s = val.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        return s[1:-1].strip()
    return s


def is_wildcard_bind(val: str) -> bool:
    s = unquote(val).lower().strip()
    return bool(re.search(r"(^|[\s,:])(0\.0\.0\.0|\*|\[::\]|\[::0\]|:::|::0?($|[:/\s]))", s))


def to_sarif(tool_name: str, filepath: str, findings: list[dict]) -> dict:
    lvl_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0"}},
            "results": [
                {
                    "ruleId": f["rule_id"],
                    "level": lvl_map.get(f["severity"], "warning"),
                    "message": {"text": f"{f['title']}: {f['detail']}"},
                    "locations": [{
                        "physicalLocation": {
                            "artifactLocation": {"uri": filepath},
                            "region": {"startLine": max(1, int(f.get("line", 1)))}
                        }
                    }],
                }
                for f in findings
            ],
        }],
    }



def is_tomcat_vulnerable(v) -> bool:
    maj, mn, pat, is_pre = v
    if (maj, mn) == (11, 0):
        return ver_lt(v, (11, 0, 30))
    if (maj, mn) == (10, 1):
        return ver_lt(v, (10, 1, 63))
    if (maj, mn) == (9, 0):
        return ver_lt(v, (9, 0, 125))
    return maj < 9


def audit_tomcat(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    if not ver_str:
        m = re.search(r"tomcat[_\s-]*version\s*[:=]\s*([0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.]+)?)", text, re.I)
        if m:
            ver_str = m.group(1)

    if ver_str:
        v = parse_version(ver_str)
        if v and is_tomcat_vulnerable(v):
            findings.append({
                "rule_id": "TOMCAT-CVE-2026-136824",
                "severity": "HIGH",
                "line": 1,
                "title": "Vulnerable Apache Tomcat release (CVE-2026-136824 / WebSocket permessage-deflate)",
                "detail": f"Detected Tomcat {ver_str}; upgrade to >= 11.0.30, 10.1.63, or 9.0.125.",
            })

    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        findings.append({
            "rule_id": "TOMCAT-XML-INVALID",
            "severity": "MEDIUM",
            "line": 1,
            "title": "Malformed server.xml",
            "detail": str(exc),
        })
        return findings

    # Shutdown command check
    port = root.attrib.get("port", "")
    shutdown = root.attrib.get("shutdown", "").strip()
    if port not in ("", "-1") and (not shutdown or shutdown.upper() == "SHUTDOWN" or len(shutdown) < 12):
        findings.append({
            "rule_id": "TOMCAT-SHUTDOWN-WEAK",
            "severity": "MEDIUM",
            "line": 1,
            "title": "Default or weak Server shutdown command",
            "detail": f"Server port={port} uses weak shutdown command '{shutdown}'; set port='-1' or high-entropy token.",
        })

    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag == "Connector":
            proto = elem.attrib.get("protocol", "HTTP/1.1")
            addr = elem.attrib.get("address", "0.0.0.0")
            if "AJP" in proto.upper():
                sec_req = elem.attrib.get("secretRequired", "true").lower()
                secret = elem.attrib.get("secret", "").strip()
                if sec_req == "false" or len(secret) < 12 or is_wildcard_bind(addr):
                    findings.append({
                        "rule_id": "TOMCAT-CVE-2026-103119-AJP",
                        "severity": "CRITICAL",
                        "line": 1,
                        "title": "Exposed or unauthenticated AJP Connector (CVE-2026-103119 risk)",
                        "detail": f"AJP connector address='{addr}' secretRequired='{sec_req}' secret_len={len(secret)}.",
                    })
            ssl_en = elem.attrib.get("SSLEnabled", "false").lower() == "true"
            scheme = elem.attrib.get("scheme", "http").lower()
            if not ssl_en and scheme == "http" and is_wildcard_bind(addr) and "AJP" not in proto.upper():
                findings.append({
                    "rule_id": "TOMCAT-HTTP-CLEARTEXT",
                    "severity": "MEDIUM",
                    "line": 1,
                    "title": "Cleartext HTTP Connector bound to wildcard address",
                    "detail": f"Connector port={elem.attrib.get('port')} binds '{addr}' without TLS.",
                })
        elif tag == "Realm":
            cls = elem.attrib.get("className", "")
            if "JNDIRealm" in cls:
                auth_mech = elem.attrib.get("authentication", "simple").upper()
                if "GSSAPI" not in auth_mech:
                    findings.append({
                        "rule_id": "TOMCAT-CVE-2026-101296-JNDI",
                        "severity": "HIGH",
                        "line": 1,
                        "title": "JNDIRealm using non-GSSAPI authentication (CVE-2026-101296 exposure)",
                        "detail": f"JNDIRealm authentication='{auth_mech}'; upgrade Tomcat and enforce hardened LDAP auth.",
                    })
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="Apache Tomcat server.xml Hardening Auditor")
    ap.add_argument("config", help="Path to server.xml")
    ap.add_argument("--version", default=None, help="Explicit Tomcat version override")
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    args = ap.parse_args()
    text = Path(args.config).read_text(encoding="utf-8")
    findings = audit_tomcat(text, args.version)
    out = to_sarif("tomcat-serverxml-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings, "count": len(findings)}
    print(json.dumps(out, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
