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


def audit_cupsd(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    for ln, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s:
            continue
        if s.startswith("#"):
            m = re.match(r"^#\s*cups[_-]?version\s*[:=]\s*(\S+)", s, re.I)
            if m and not version_override:
                ver_str = m.group(1)
            continue
        low = s.lower()
        if re.match(r"^(?:port|listen)\s+(?:631|\*:631|0\.0\.0\.0:631|\[::\]:631)\b", low):
            findings.append({"rule_id": "CUPS-NETWORK-LISTEN-631", "severity": "CRITICAL", "line": ln,
                             "title": "cupsd listening on network port 631 (CVE-2026-34980 RCE exposure)",
                             "detail": "Bind strictly to Listen localhost:631 or Unix domain socket."})
        elif re.match(r"^browsing\s+(?:on|yes)\b", low):
            findings.append({"rule_id": "CUPS-BROWSING-ENABLED", "severity": "HIGH", "line": ln,
                             "title": "CUPS printer browsing/discovery enabled",
                             "detail": "Set Browsing Off to avoid remote printer advertisement attacks."})
        elif re.match(r"^webinterface\s+(?:yes|on)\b", low):
            findings.append({"rule_id": "CUPS-WEBINTERFACE-ENABLED", "severity": "MEDIUM", "line": ln,
                             "title": "CUPS WebInterface enabled", "detail": "Set WebInterface No on headless servers."})
        elif re.match(r"^allow\s+(?:all|@local)\b", low):
            findings.append({"rule_id": "CUPS-BROAD-ALLOW-ACL", "severity": "HIGH", "line": ln,
                             "title": "Overly broad Allow ACL in cupsd.conf",
                             "detail": f"Directive '{s}' permits unauthenticated network print-job access."})
        elif re.match(r"^defaultencryption\s+never\b", low):
            findings.append({"rule_id": "CUPS-NO-ENCRYPTION", "severity": "HIGH", "line": ln,
                             "title": "DefaultEncryption set to Never", "detail": "Set DefaultEncryption Required."})

    if ver_str:
        v = parse_version(ver_str)
        if v and ver_lt(v, (2, 4, 21)):
            findings.append({"rule_id": "CUPS-CVE-2026-107888-34980", "severity": "CRITICAL", "line": 1,
                             "title": "Unpatched OpenPrinting CUPS <= 2.4.20 (CVE-2026-107888 UAF & CVE-2026-34980 RCE)",
                             "detail": f"Detected CUPS {ver_str}; upgrade to patched release >= 2.4.21."})
    return findings


def main():
    ap = argparse.ArgumentParser(description="OpenPrinting CUPS cupsd.conf Hardening Auditor")
    ap.add_argument("config")
    ap.add_argument("--version", dest="ver")
    ap.add_argument("--format", choices=("json", "sarif"), default="json")
    args = ap.parse_args()
    text = open(args.config, encoding="utf-8").read()
    findings = audit_cupsd(text, args.ver)
    out = to_sarif("cups-cupsd-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings}
    print(json.dumps(out, indent=2))
    sys.exit(2 if findings else 0)


if __name__ == "__main__":
    main()
