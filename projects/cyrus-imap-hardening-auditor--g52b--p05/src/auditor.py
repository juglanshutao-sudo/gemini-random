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


def audit_cyrus(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    tls_cert = False
    for ln, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s:
            continue
        if s.startswith("#"):
            m = re.match(r"^#\s*cyrus[_-]?version\s*[:=]\s*(\S+)", s, re.I)
            if m and not version_override:
                ver_str = m.group(1)
            continue
        m_kv = re.match(r"^([a-z0-9_]+)\s*:\s*(.+)$", s, re.I)
        if not m_kv:
            continue
        key, val = m_kv.group(1).lower(), m_kv.group(2).strip().lower()
        if key == "allowplaintext" and val in ("1", "yes", "true", "on"):
            findings.append({"rule_id": "CYRUS-ALLOW-PLAINTEXT", "severity": "HIGH", "line": ln,
                             "title": "Plaintext IMAP authentication enabled", "detail": "Set allowplaintext: 0 to require TLS."})
        elif key == "allowanonymouslogin" and val in ("1", "yes", "true", "on"):
            findings.append({"rule_id": "CYRUS-ANONYMOUS-LOGIN", "severity": "HIGH", "line": ln,
                             "title": "Anonymous IMAP login enabled", "detail": "Set allowanonymouslogin: 0."})
        elif key == "httpmodules" and "jmap" in val:
            findings.append({"rule_id": "CYRUS-JMAP-EXPOSED", "severity": "MEDIUM", "line": ln,
                             "title": "JMAP module exposed (audit shared mailbox ACLs for CVE-2026-61910)",
                             "detail": "Restrict JMAP or upgrade Cyrus IMAP >= 3.12.4 / 3.10.4 / 3.8.8."})
        elif key == "tls_versions" and any(old in val for old in ("tls1_0", "tls1_1", "ssl3")):
            findings.append({"rule_id": "CYRUS-WEAK-TLS", "severity": "HIGH", "line": ln,
                             "title": "Deprecated TLS/SSL protocol enabled", "detail": f"tls_versions='{val}' permits legacy TLS."})
        elif key == "tls_server_cert" and val:
            tls_cert = True

    if ver_str:
        v = parse_version(ver_str)
        if v:
            maj, mn, pat, rel = v
            if (maj, mn) == (3, 12) and ver_lt(v, (3, 12, 4)) or (maj, mn) == (3, 10) and ver_lt(v, (3, 10, 4)) or (maj, mn) <= (3, 8) and ver_lt(v, (3, 8, 8)):
                findings.append({"rule_id": "CYRUS-CVE-2026-47087-61910", "severity": "CRITICAL", "line": 1,
                                 "title": "Unpatched Cyrus IMAP (CVE-2026-47087 URLAUTH & CVE-2026-61910 JMAP)",
                                 "detail": f"Detected Cyrus IMAP {ver_str}; upgrade to >= 3.12.4 / 3.10.4 / 3.8.8."})
    if not tls_cert:
        findings.append({"rule_id": "CYRUS-MISSING-TLS-CERT", "severity": "HIGH", "line": 1,
                         "title": "Missing tls_server_cert directive", "detail": "Configure tls_server_cert and tls_server_key."})
    return findings


def main():
    ap = argparse.ArgumentParser(description="Cyrus IMAP imapd.conf Hardening Auditor")
    ap.add_argument("config")
    ap.add_argument("--version", dest="ver")
    ap.add_argument("--format", choices=("json", "sarif"), default="json")
    args = ap.parse_args()
    text = open(args.config, encoding="utf-8").read()
    findings = audit_cyrus(text, args.ver)
    out = to_sarif("cyrus-imap-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings}
    print(json.dumps(out, indent=2))
    sys.exit(2 if findings else 0)


if __name__ == "__main__":
    main()
