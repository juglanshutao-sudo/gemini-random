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


def audit_dropbear(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    for ln, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s:
            continue
        if s.startswith("#"):
            m = re.match(r"^#\s*dropbear[_-]?version\s*[:=]\s*(\S+)", s, re.I)
            if m and not version_override:
                ver_str = m.group(1)
            continue
        low = s.lower()
        if re.search(r"ecdsa|dropbear_ecdsa_host_key", low):
            findings.append({"rule_id": "DROPBEAR-ECDSA-TIMING-RISK", "severity": "HIGH", "line": ln,
                             "title": "ECDSA host/auth key exposed to libtomcrypt timing side-channel (CVE-2026-146431)",
                             "detail": "Prefer Ed25519 host keys and upgrade Dropbear + libtomcrypt >= 2026.95."})
        if re.search(r"""(?:^|[\s"'])-a(?:[\s"']|$)|gatewayports\s*[:=]\s*(?:1|yes|true)""", low):
            findings.append({"rule_id": "DROPBEAR-REMOTE-PORT-FWD", "severity": "HIGH", "line": ln,
                             "title": "Remote port forwarding bound to wildcard (-a)", "detail": "Remove -a flag to restrict forwarding."})
        if re.search(r"passwordauth\s*[:=]\s*(?:1|yes|true)|allow_password_auth\s*=\s*1", low):
            findings.append({"rule_id": "DROPBEAR-PASSWORD-AUTH", "severity": "MEDIUM", "line": ln,
                             "title": "Password authentication enabled (missing -s)", "detail": "Pass -s to enforce public-key authentication only."})
        if re.search(r"rootpasswordauth\s*[:=]\s*(?:1|yes|true)|permitrootlogin\s*[:=]\s*yes", low):
            findings.append({"rule_id": "DROPBEAR-ROOT-PASSWORD", "severity": "CRITICAL", "line": ln,
                             "title": "Root password login enabled (missing -g/-w)", "detail": "Pass -w or -g to block root password logins."})
        if re.search(r"-p\s+(?:0\.0\.0\.0|\[::\]):\d+", low):
            findings.append({"rule_id": "DROPBEAR-WILDCARD-LISTEN", "severity": "MEDIUM", "line": ln,
                             "title": "Dropbear listening on wildcard interface", "detail": "Bind to a dedicated management interface."})

    if ver_str:
        v = parse_version(ver_str)
        if v and ver_lt(v, (2026, 95, 0)):
            findings.append({"rule_id": "DROPBEAR-CVE-2026-146431-159628", "severity": "CRITICAL", "line": 1,
                             "title": "Unpatched Dropbear < 2026.95 (CVE-2026-146431 ECDSA timing & CVE-2026-159628 auth)",
                             "detail": f"Detected Dropbear {ver_str}; upgrade to >= 2026.95 with patched libtomcrypt."})
    return findings


def main():
    ap = argparse.ArgumentParser(description="Dropbear SSH Configuration Hardening Auditor")
    ap.add_argument("config")
    ap.add_argument("--version", dest="ver")
    ap.add_argument("--format", choices=("json", "sarif"), default="json")
    args = ap.parse_args()
    text = open(args.config, encoding="utf-8").read()
    findings = audit_dropbear(text, args.ver)
    out = to_sarif("dropbear-ssh-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings}
    print(json.dumps(out, indent=2))
    sys.exit(2 if findings else 0)


if __name__ == "__main__":
    main()
