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


def audit_cyrus(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    effective: dict[str, tuple[int, str]] = {}
    for ln, raw in enumerate(text.splitlines(), 1):
        s_raw = raw.strip()
        if not s_raw:
            continue
        if s_raw.startswith("#"):
            m = re.match(r"^#\s*cyrus[_-]?version\s*[:=]\s*(\S+)", s_raw, re.I)
            if m and not version_override:
                ver_str = m.group(1)
            continue
        s = strip_inline_comment(s_raw, "#")
        m_kv = re.match(r"^([a-z0-9_]+)\s*:\s*(.*)$", s, re.I)
        if not m_kv:
            continue
        key = m_kv.group(1).lower()
        val = unquote(m_kv.group(2)).lower()
        effective[key] = (ln, val)

    if "allowplaintext" in effective and effective["allowplaintext"][1] in ("1", "yes", "true", "on"):
        findings.append({"rule_id": "CYRUS-ALLOW-PLAINTEXT", "severity": "HIGH", "line": effective["allowplaintext"][0],
                         "title": "Plaintext IMAP authentication enabled", "detail": "Set allowplaintext: 0 to require TLS."})
    if "allowanonymouslogin" in effective and effective["allowanonymouslogin"][1] in ("1", "yes", "true", "on"):
        findings.append({"rule_id": "CYRUS-ANONYMOUS-LOGIN", "severity": "HIGH", "line": effective["allowanonymouslogin"][0],
                         "title": "Anonymous IMAP login enabled", "detail": "Set allowanonymouslogin: 0."})
    if "httpmodules" in effective and "jmap" in effective["httpmodules"][1].split():
        findings.append({"rule_id": "CYRUS-JMAP-EXPOSED", "severity": "MEDIUM", "line": effective["httpmodules"][0],
                         "title": "JMAP module exposed (audit shared mailbox ACLs for CVE-2026-61910)",
                         "detail": "Restrict JMAP or upgrade Cyrus IMAP >= 3.12.4 / 3.10.4 / 3.8.8."})
    if "tls_versions" in effective:
        ln, val = effective["tls_versions"]
        toks = set(val.split())
        if toks & {"tls1", "tls1_0", "tls1_1", "ssl2", "ssl3"}:
            findings.append({"rule_id": "CYRUS-WEAK-TLS", "severity": "HIGH", "line": ln,
                             "title": "Deprecated TLS/SSL protocol enabled", "detail": f"tls_versions='{val}' permits legacy TLS."})

    cert_val = effective.get("tls_server_cert", (1, ""))[1]
    if not cert_val or cert_val in ("disabled", "none", "false", "0"):
        findings.append({"rule_id": "CYRUS-MISSING-TLS-CERT", "severity": "HIGH", "line": 1,
                         "title": "Missing tls_server_cert directive", "detail": "Configure tls_server_cert and tls_server_key."})

    if ver_str:
        v = parse_version(ver_str)
        if v:
            maj, mn, pat, rel = v
            patched = ((maj, mn) == (3, 8) and not ver_lt(v, (3, 8, 8))) or ((maj, mn) == (3, 10) and not ver_lt(v, (3, 10, 4))) or not ver_lt(v, (3, 12, 4))
            if not patched:
                findings.append({"rule_id": "CYRUS-CVE-2026-47087-61910", "severity": "CRITICAL", "line": 1,
                                 "title": "Unpatched Cyrus IMAP (CVE-2026-47087 URLAUTH & CVE-2026-61910 JMAP)",
                                 "detail": f"Detected Cyrus IMAP {ver_str}; upgrade to >= 3.12.4 / 3.10.4 / 3.8.8."})
    return findings


def main():
    ap = argparse.ArgumentParser(description="Cyrus IMAP imapd.conf Hardening Auditor")
    ap.add_argument("config")
    ap.add_argument("--version", dest="ver")
    ap.add_argument("--format", choices=("json", "sarif"), default="json")
    args = ap.parse_args()
    with open(args.config, encoding="utf-8") as fh:
        text = fh.read()
    findings = audit_cyrus(text, args.ver)
    out = to_sarif("cyrus-imap-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings}
    print(json.dumps(out, indent=2))
    sys.exit(2 if findings else 0)


if __name__ == "__main__":
    main()
