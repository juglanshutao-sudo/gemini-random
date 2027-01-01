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


def audit_dnsmasq(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    bind_interfaces = False
    for ln, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s:
            continue
        if s.startswith("#"):
            m = re.match(r"^#\s*dnsmasq[_-]?version\s*[:=]\s*(\S+)", s, re.I)
            if m and not version_override:
                ver_str = m.group(1)
            continue
        low = s.lower()
        if low in ("bind-interfaces", "bind-dynamic"):
            bind_interfaces = True
        elif low.startswith("listen-address="):
            val = low.split("=", 1)[1].strip()
            if is_wildcard_bind(val):
                findings.append({"rule_id": "DNSMASQ-WILDCARD-LISTEN", "severity": "CRITICAL", "line": ln,
                                 "title": "dnsmasq listening on wildcard address",
                                 "detail": f"listen-address={val} exposes DNS/DHCPv6 surface externally."})
        elif low.startswith("enable-tftp"):
            findings.append({"rule_id": "DNSMASQ-TFTP-ENABLED", "severity": "HIGH", "line": ln,
                             "title": "Unauthenticated TFTP server enabled", "detail": "Disable enable-tftp unless strictly isolated."})
        elif low.startswith("user=root"):
            findings.append({"rule_id": "DNSMASQ-RUN-AS-ROOT", "severity": "CRITICAL", "line": ln,
                             "title": "dnsmasq configured to run as root", "detail": "Set user=dnsmasq or nobody."})
        elif low.startswith("add-subnet"):
            findings.append({"rule_id": "DNSMASQ-EDNS0-SUBNET-RISK", "severity": "HIGH", "line": ln,
                             "title": "EDNS0 client-subnet forwarding enabled (CVE-2026-4893)",
                             "detail": "Ensure dnsmasq >= 2.93 / 2.92rel2 and restrict upstream resolvers."})

    if not bind_interfaces:
        findings.append({"rule_id": "DNSMASQ-MISSING-BIND-INTERFACES", "severity": "MEDIUM", "line": 1,
                         "title": "Missing bind-interfaces / bind-dynamic directive",
                         "detail": "Set bind-interfaces to avoid wildcard socket binding."})
    if ver_str:
        v = parse_version(ver_str)
        if v and ver_lt(v, (2, 93, 0)) and "rel2" not in ver_str.lower():
            findings.append({"rule_id": "DNSMASQ-CVE-2026-2291-149676", "severity": "CRITICAL", "line": 1,
                             "title": "Unpatched dnsmasq < 2.92rel2 / 2.93 (CVE-2026-2291/4890-4893 & CVE-2026-149676)",
                             "detail": f"Detected dnsmasq {ver_str}; upgrade to patched release."})
    return findings


def main():
    ap = argparse.ArgumentParser(description="Dnsmasq Configuration Hardening Auditor")
    ap.add_argument("config")
    ap.add_argument("--version", dest="ver")
    ap.add_argument("--format", choices=("json", "sarif"), default="json")
    args = ap.parse_args()
    text = open(args.config, encoding="utf-8").read()
    findings = audit_dnsmasq(text, args.ver)
    out = to_sarif("dnsmasq-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings}
    print(json.dumps(out, indent=2))
    sys.exit(2 if findings else 0)


if __name__ == "__main__":
    main()
