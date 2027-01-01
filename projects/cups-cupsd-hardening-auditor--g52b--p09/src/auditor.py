import argparse
import json
import re
import sys
import urllib.parse


def strip_inline_comment(line: str, marker: str = "#") -> str:
    out, in_q, esc = [], None, False
    for ch in line:
        if esc:
            out.append(ch)
            esc = False
            continue
        if ch == "\\":
            out.append(ch)
            esc = True
            continue
        if ch in ("\"", "'") and in_q is None:
            in_q = ch
        elif ch == in_q:
            in_q = None
        elif ch == marker and in_q is None:
            break
        out.append(ch)
    return "".join(out).strip()


def unquote(val: str) -> str:
    s = val.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("\"", "'"):
        return s[1:-1].strip()
    return s


def parse_version(s: str) -> tuple[int, int, int, int] | None:
    m = re.match(r"\s*v?(\d+)\.(\d+)(?:\.(\d+))?(?:[-_~]?(rc|alpha|beta|pre|dev)(\d*))?", s.strip(), re.I)
    if not m:
        return None
    maj, mn, pat = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
    tag = (m.group(4) or "").lower()
    is_rel = 0 if tag in ("rc", "alpha", "beta", "pre", "dev") else 1
    return (maj, mn, pat, is_rel)


def ver_lt(v: tuple[int, int, int, int], target: tuple[int, int, int]) -> bool:
    return v < (target[0], target[1], target[2], 1)


def is_wildcard_bind(val: str) -> bool:
    s = unquote(val).replace("[", "").replace("]", "").lower()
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
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(seen.values())}},
            "results": results,
        }],
    }


def audit_cupsd(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    for ln, raw in enumerate(text.splitlines(), 1):
        s_raw = raw.strip()
        if not s_raw:
            continue
        if s_raw.startswith("#"):
            m = re.match(r"^#\s*cups[_-]?version\s*[:=]\s*(\S+)", s_raw, re.I)
            if m and not version_override:
                ver_str = m.group(1)
            continue
        s = strip_inline_comment(s_raw, "#")
        if not s:
            continue
        low = s.lower()
        if re.match(r"^port\s+\d+\b", low) or re.match(r"^listen\s+(?:\*|0\.0\.0\.0|\[::\])(?::\d+)?\b", low):
            findings.append({"rule_id": "CUPS-NETWORK-LISTEN-631", "severity": "CRITICAL", "line": ln,
                             "title": "cupsd listening on network interface (CVE-2026-34980 RCE exposure)",
                             "detail": f"Directive '{s}' exposes IPP externally; bind strictly to Listen localhost:631."})
        elif re.match(r"^browsing\s+(?:on|yes)\b", low):
            findings.append({"rule_id": "CUPS-BROWSING-ENABLED", "severity": "HIGH", "line": ln,
                             "title": "CUPS printer browsing/discovery enabled",
                             "detail": "Set Browsing Off to avoid remote printer advertisement attacks."})
        elif re.match(r"^webinterface\s+(?:yes|on)\b", low):
            findings.append({"rule_id": "CUPS-WEBINTERFACE-ENABLED", "severity": "MEDIUM", "line": ln,
                             "title": "CUPS WebInterface enabled", "detail": "Set WebInterface No on headless servers."})
        elif re.match(r"^allow\s+(?:from\s+)?(?:all|@local|0\.0\.0\.0/0|::/0)\b", low):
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
    with open(args.config, encoding="utf-8") as fh:
        text = fh.read()
    findings = audit_cupsd(text, args.ver)
    out = to_sarif("cups-cupsd-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings}
    print(json.dumps(out, indent=2))
    sys.exit(2 if findings else 0)


if __name__ == "__main__":
    main()
