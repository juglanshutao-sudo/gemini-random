"""Offline Apache Tomcat server.xml Hardening Auditor V2 (CVE-2026-136824 / CVE-2026-101296 / CVE-2026-103119)."""

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


import ipaddress
import urllib.parse


def parse_version(raw: str):
    """Parse semver distinguishing true prereleases (rc/alpha/beta/pre/dev/M1) from distro patch suffixes (-1, -1ubuntu1)."""
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?(?:([-_~]?)([A-Za-z0-9.]+))?", raw.strip())
    if not m:
        return None
    maj, mn = int(m.group(1)), int(m.group(2))
    pat = int(m.group(3)) if m.group(3) is not None else 0
    sep, suffix = m.group(4) or "", (m.group(5) or "").lower()
    is_pre = False
    if suffix:
        if sep == "~" or re.match(r"^(rc|alpha|beta|pre|dev|m\d+|snapshot)", suffix):
            is_pre = True
    return (maj, mn, pat, is_pre)


def ver_lt(v, target: tuple[int, int, int]) -> bool:
    maj, mn, pat, is_pre = v
    core = (maj, mn, pat)
    return core < target or (core == target and is_pre)


def strip_inline_comment(line: str, markers: str = "#;") -> str:
    in_sq = False
    in_dq = False
    esc = False
    out = []
    for ch in line:
        if esc:
            out.append(ch)
            esc = False
            continue
        if ch == "\\" and (in_sq or in_dq):
            out.append(ch)
            esc = True
            continue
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
    s = unquote(val).strip().lower()
    if not s:
        return False
    for tok in re.split(r"[\s,]+", s):
        if tok in ("*", "0.0.0.0", "::", "[::]", ":::"):
            return True
        host = tok
        if host.startswith("[") and "]" in host:
            host = host[1:host.index("]")]
        elif host.count(":") == 1 and not host.startswith(":"):
            host = host.split(":", 1)[0]
        if "/" in host:
            try:
                net = ipaddress.ip_network(host, strict=False)
                if net.prefixlen == 0:
                    return True
            except ValueError:
                pass
            continue
        try:
            if ipaddress.ip_address(host).is_unspecified:
                return True
        except ValueError:
            pass
    return False


def to_sarif(tool_name: str, filepath: str, findings: list[dict]) -> dict:
    lvl_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    sev_score = {"CRITICAL": "9.5", "HIGH": "8.0", "MEDIUM": "5.5", "LOW": "3.0"}
    rules_seen = {}
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules_seen:
            rules_seen[rid] = {
                "id": rid,
                "shortDescription": {"text": f["title"]},
                "properties": {"security-severity": sev_score.get(f["severity"], "5.0")},
            }
    uri = urllib.parse.quote(filepath.replace("\\", "/"), safe="/:")
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(rules_seen.values())}},
            "results": [
                {
                    "ruleId": f["rule_id"],
                    "level": lvl_map.get(f["severity"], "warning"),
                    "message": {"text": f"{f['title']}: {f['detail']}"},
                    "locations": [{
                        "physicalLocation": {
                            "artifactLocation": {"uri": uri},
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
    if (maj, mn) == (10, 0):
        return True  # EOL 10.0.x
    if (maj, mn) == (9, 0):
        return ver_lt(v, (9, 0, 125))
    return maj < 9


def audit_tomcat(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    if not ver_str:
        # Take the LAST explicit standalone directive comment (avoids narrative comment spoofing)
        matches = re.findall(r"<!--\s*tomcat[_-]?version\s*[:=]\s*([0-9]+\.[0-9]+(?:\.[0-9]+)?(?:[-_~]?[A-Za-z0-9.]+)?)\s*-->", text, re.I)
        if matches:
            ver_str = matches[-1]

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

    # Tomcat defaults: Server port=8005, shutdown="SHUTDOWN"
    port = root.attrib.get("port", "8005").strip()
    shutdown = root.attrib.get("shutdown", "SHUTDOWN").strip()
    if port != "-1" and (not shutdown or shutdown.upper() == "SHUTDOWN" or len(shutdown) < 12):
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
            proto = elem.attrib.get("protocol", "HTTP/1.1").strip()
            if "AJP" in proto.upper():
                # Tomcat 9.0.31+/10/11 default AJP address is loopback 127.0.0.1
                addr = elem.attrib.get("address", "127.0.0.1").strip()
                sec_req = elem.attrib.get("secretRequired", "true").strip().lower()
                secret = elem.attrib.get("secret", "").strip()
                if sec_req == "false" or len(secret) < 12 or is_wildcard_bind(addr):
                    findings.append({
                        "rule_id": "TOMCAT-CVE-2026-103119-AJP",
                        "severity": "CRITICAL",
                        "line": 1,
                        "title": "Exposed or unauthenticated AJP Connector (CVE-2026-103119 risk)",
                        "detail": f"AJP connector address='{addr}' secretRequired='{sec_req}' secret_len={len(secret)}.",
                    })
            else:
                addr = elem.attrib.get("address", "0.0.0.0").strip()
                ssl_en = elem.attrib.get("SSLEnabled", "false").strip().lower() == "true"
                scheme = elem.attrib.get("scheme", "http").strip().lower()
                if not ssl_en and scheme == "http" and is_wildcard_bind(addr):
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
                auth_mech = elem.attrib.get("authentication", "simple").strip().upper()
                if auth_mech != "GSSAPI":
                    findings.append({
                        "rule_id": "TOMCAT-CVE-2026-101296-JNDI",
                        "severity": "HIGH",
                        "line": 1,
                        "title": "JNDIRealm using non-GSSAPI authentication (CVE-2026-101296 exposure)",
                        "detail": f"JNDIRealm authentication='{auth_mech}'; upgrade Tomcat and enforce GSSAPI.",
                    })
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="Apache Tomcat server.xml Hardening Auditor")
    ap.add_argument("config", help="Path to server.xml")
    ap.add_argument("--version", default=None)
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    args = ap.parse_args()
    text = Path(args.config).read_text(encoding="utf-8")
    findings = audit_tomcat(text, args.version)
    out = to_sarif("tomcat-serverxml-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings, "count": len(findings)}
    print(json.dumps(out, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
