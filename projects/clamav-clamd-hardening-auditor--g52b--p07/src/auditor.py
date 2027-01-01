import argparse
import json
import re
import sys
import urllib.parse


def parse_version(s: str) -> tuple[int, int, int, int] | None:
    """Parse version string -> (major, minor, patch, is_release). Prereleases sort before final release."""
    m = re.match(r"\s*v?(\d+)\.(\d+)(?:\.(\d+))?(?:[-_~]?(rc|alpha|beta|pre|dev|rel)(\d*))?", s.strip(), re.I)
    if not m:
        return None
    maj, mn, pat = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
    tag = (m.group(4) or "").lower()
    is_rel = 0 if tag in ("rc", "alpha", "beta", "pre", "dev") else 1
    return (maj, mn, pat, is_rel)


def ver_lt(v: tuple[int, int, int, int], target: tuple[int, int, int]) -> bool:
    return v < (target[0], target[1], target[2], 1)


def is_wildcard_bind(val: str) -> bool:
    s = val.strip().strip("\"'").replace("[", "").replace("]", "").lower()
    return s in ("*", "0.0.0.0", "0.0.0.0/0", "::", "::/0", "all", "any")


def to_sarif(tool_name: str, target_path: str, findings: list[dict]) -> dict:
    seen: dict[str, dict] = {}
    results = []
    uri = urllib.parse.quote(target_path, safe="/:.")
    for f in findings:
        rid = f["rule_id"]
        if rid not in seen:
            seen[rid] = {"id": rid, "name": rid, "shortDescription": {"text": f["title"]}}
        lvl = "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning"
        results.append({
            "ruleId": rid,
            "level": lvl,
            "message": {"text": f"{f['title']}: {f['detail']}"},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": uri},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0", "rules": list(seen.values())}},
            "results": results,
        }],
    }


def audit_clamd(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    has_user = False
    tcp_port = False
    tcp_addr = None
    for ln, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s:
            continue
        if s.startswith("#"):
            m = re.match(r"^#\s*clamav[_-]?version\s*[:=]\s*(\S+)", s, re.I)
            if m and not version_override:
                ver_str = m.group(1)
            continue
        parts = s.split(None, 1)
        key = parts[0].lower()
        val = parts[1].strip() if len(parts) > 1 else ""
        if key == "tcpsocket":
            tcp_port = True
        elif key == "tcpaddr":
            tcp_addr = val
            if is_wildcard_bind(val):
                findings.append({"rule_id": "CLAMAV-WILDCARD-TCPADDR", "severity": "CRITICAL", "line": ln,
                                 "title": "clamd TCPAddr bound to wildcard interface",
                                 "detail": f"TCPAddr '{val}' exposes clamd parsers (CVE-2026-20338/20213) to untrusted networks."})
        elif key == "user":
            has_user = True
            if val.lower() == "root":
                findings.append({"rule_id": "CLAMAV-RUN-AS-ROOT", "severity": "CRITICAL", "line": ln,
                                 "title": "clamd configured to run as root", "detail": "Set User clamav."})
        elif key == "allowallmatchscan" and val.lower() in ("yes", "true", "1"):
            findings.append({"rule_id": "CLAMAV-ALLMATCH-DOS", "severity": "MEDIUM", "line": ln,
                             "title": "AllowAllMatchScan enabled (CPU amplification risk)", "detail": "Disable AllowAllMatchScan unless required."})
        elif key == "maxfilesize" and val.rstrip("mMgG").isdigit():
            mb = int(val.rstrip("mMgG")) * (1024 if val.lower().endswith("g") else 1)
            if mb == 0 or mb > 250:
                findings.append({"rule_id": "CLAMAV-EXCESSIVE-MAXFILESIZE", "severity": "HIGH", "line": ln,
                                 "title": "Excessive or unlimited MaxFileSize", "detail": f"MaxFileSize '{val}' amplifies archive/PE parser DoS."})

    if tcp_port and tcp_addr is None:
        findings.append({"rule_id": "CLAMAV-TCP-NO-BIND-ADDR", "severity": "CRITICAL", "line": 1,
                         "title": "TCPSocket enabled without TCPAddr restriction",
                         "detail": "Set TCPAddr 127.0.0.1 or use LocalSocket only."})
    if not has_user:
        findings.append({"rule_id": "CLAMAV-MISSING-USER", "severity": "HIGH", "line": 1,
                         "title": "Missing non-root User directive", "detail": "Configure User clamav."})
    if ver_str:
        v = parse_version(ver_str)
        if v and ver_lt(v, (1, 4, 4)):
            findings.append({"rule_id": "CLAMAV-CVE-2026-20338-20213", "severity": "CRITICAL", "line": 1,
                             "title": "Unpatched ClamAV < 1.4.4 (CVE-2026-20338 Zip & CVE-2026-20213 PE parser)",
                             "detail": f"Detected ClamAV {ver_str}; upgrade to patched release >= 1.4.4."})
    return findings


def main():
    ap = argparse.ArgumentParser(description="ClamAV clamd.conf Hardening Auditor")
    ap.add_argument("config")
    ap.add_argument("--version", dest="ver")
    ap.add_argument("--format", choices=("json", "sarif"), default="json")
    args = ap.parse_args()
    text = open(args.config, encoding="utf-8").read()
    findings = audit_clamd(text, args.ver)
    out = to_sarif("clamav-clamd-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings}
    print(json.dumps(out, indent=2))
    sys.exit(2 if findings else 0)


if __name__ == "__main__":
    main()
