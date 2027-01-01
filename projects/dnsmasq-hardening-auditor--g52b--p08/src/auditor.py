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


def _is_dnsmasq_vulnerable(ver_str: str) -> bool:
    m = re.match(r"^\s*v?(\d+)\.(\d+)(?:rel(\d+))?(?:[-_~]?(rc|alpha|beta|pre|dev)\d*)?\s*$", ver_str.strip(), re.I)
    if not m:
        v = parse_version(ver_str)
        return bool(v and ver_lt(v, (2, 93, 0)))
    maj, mn = int(m.group(1)), int(m.group(2))
    rel = int(m.group(3)) if m.group(3) else 0
    is_pre = bool(m.group(4))
    if (maj, mn) > (2, 92):
        return (maj, mn) == (2, 93) and is_pre
    if (maj, mn) < (2, 92):
        return True
    return rel < 2 or is_pre


def audit_dnsmasq(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    bind_interfaces = False
    for ln, raw in enumerate(text.splitlines(), 1):
        s_raw = raw.strip()
        if not s_raw:
            continue
        if s_raw.startswith("#"):
            m = re.match(r"^#\s*dnsmasq[_-]?version\s*[:=]\s*(\S+)", s_raw, re.I)
            if m and not version_override:
                ver_str = m.group(1)
            continue
        s = strip_inline_comment(s_raw, "#")
        if not s:
            continue
        low = s.lower()
        if low in ("bind-interfaces", "bind-dynamic"):
            bind_interfaces = True
        elif re.match(r"^listen-address\s*=", low):
            val = low.split("=", 1)[1].strip()
            for tok in val.split(","):
                if is_wildcard_bind(tok):
                    findings.append({"rule_id": "DNSMASQ-WILDCARD-LISTEN", "severity": "CRITICAL", "line": ln,
                                     "title": "dnsmasq listening on wildcard address",
                                     "detail": f"listen-address={val} exposes DNS/DHCPv6 surface externally."})
                    break
        elif re.match(r"^enable-tftp(?:\s*=\s*(?!false|0|no).*)?$", low):
            findings.append({"rule_id": "DNSMASQ-TFTP-ENABLED", "severity": "HIGH", "line": ln,
                             "title": "Unauthenticated TFTP server enabled", "detail": "Disable enable-tftp unless strictly isolated."})
        elif re.match(r"^user\s*=\s*root\b", low):
            findings.append({"rule_id": "DNSMASQ-RUN-AS-ROOT", "severity": "CRITICAL", "line": ln,
                             "title": "dnsmasq configured to run as root", "detail": "Set user=dnsmasq or nobody."})
        elif re.match(r"^add-subnet\b", low):
            findings.append({"rule_id": "DNSMASQ-EDNS0-SUBNET-RISK", "severity": "HIGH", "line": ln,
                             "title": "EDNS0 client-subnet forwarding enabled (CVE-2026-4893)",
                             "detail": "Ensure dnsmasq >= 2.92rel2 / 2.93 and restrict upstream resolvers."})

    if not bind_interfaces:
        findings.append({"rule_id": "DNSMASQ-MISSING-BIND-INTERFACES", "severity": "MEDIUM", "line": 1,
                         "title": "Missing bind-interfaces / bind-dynamic directive",
                         "detail": "Set bind-interfaces to avoid wildcard socket binding."})
    if ver_str and _is_dnsmasq_vulnerable(ver_str):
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
    with open(args.config, encoding="utf-8") as fh:
        text = fh.read()
    findings = audit_dnsmasq(text, args.ver)
    out = to_sarif("dnsmasq-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings}
    print(json.dumps(out, indent=2))
    sys.exit(2 if findings else 0)


if __name__ == "__main__":
    main()
