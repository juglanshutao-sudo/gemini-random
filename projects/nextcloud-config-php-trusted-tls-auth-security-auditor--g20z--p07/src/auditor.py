"""Nextcloud config.php Security Auditor CLI (Text/JSON/SARIF 2.1.0, V2)."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def to_sarif(tool_name: str, findings: list[dict], target: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0"}},
            "results": [
                {
                    "ruleId": f["rule_id"],
                    "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
                    "message": {"text": f["message"]},
                    "locations": [{"physicalLocation": {"artifactLocation": {"uri": target}, "region": {"startLine": max(1, int(f.get("line", 1)))}}}],
                }
                for f in findings
            ],
        }],
    }


def _strip_php_comments(text: str) -> str:
    """Quote-aware PHP comment stripper (preserves // and # inside single/double-quoted strings)."""
    out: list[str] = []
    i, n = 0, len(text)
    in_quote: str | None = None
    while i < n:
        ch = text[i]
        if in_quote:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == in_quote:
                in_quote = None
            i += 1
        else:
            if ch in ("'", '"'):
                in_quote = ch
                out.append(ch)
                i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "*":
                end = text.find("*/", i + 2)
                if end == -1:
                    break
                # Preserve newlines for accurate line numbers
                out.append("\n" * text[i:end + 2].count("\n"))
                i = end + 2
            elif (ch == "/" and i + 1 < n and text[i + 1] == "/") or ch == "#":
                while i < n and text[i] != "\n":
                    i += 1
            else:
                out.append(ch)
                i += 1
    return "".join(out)


def _is_php_truthy(val: str | None) -> bool:
    return val is not None and val.strip().lower() in ("true", "1")


def _is_php_falsy(val: str | None) -> bool:
    return val is not None and val.strip().lower() in ("false", "0")


def audit_nextcloud_config(text: str) -> list[dict]:
    findings: list[dict] = []
    cleaned = _strip_php_comments(text)
    lines = cleaned.splitlines()

    def find_kv(key: str) -> tuple[str | None, int]:
        pat = re.compile(rf"""['"]{re.escape(key)}['"]\s*=>\s*([^,\n]+?)(?:,|\s*$)""")
        for idx, raw in enumerate(lines, 1):
            m = pat.search(raw.strip())
            if m:
                return m.group(1).strip().strip("'\""), idx
        return None, 1

    td_match = re.search(r"""['"]trusted_domains['"]\s*=>\s*(?:array\s*\(|\[)(.*?)(?:\)|\])""", cleaned, flags=re.S)
    if td_match:
        block = td_match.group(1)
        doms = re.findall(r"""['"]([^'"]+)['"]""", block)
        for d in doms:
            dl = d.strip().lower()
            if dl == "*" or dl.startswith("*.") or dl.startswith("0.0.0.0") or dl in ("::", "[::]", "::ffff:0.0.0.0"):
                findings.append({"rule_id": "NC-HOST-001", "severity": "CRITICAL", "line": 1,
                                 "message": f"trusted_domains contains unsafe wildcard/bind entry '{d}', enabling Host header poisoning."})
                break

    dbg, ln = find_kv("debug")
    if _is_php_truthy(dbg):
        findings.append({"rule_id": "NC-DBG-001", "severity": "HIGH", "line": ln,
                         "message": "debug => true/1 exposes stack traces and internal state in production."})

    local_ssrf, ln = find_kv("allow_local_remote_servers")
    if _is_php_truthy(local_ssrf):
        findings.append({"rule_id": "NC-SSRF-001", "severity": "CRITICAL", "line": ln,
                         "message": "allow_local_remote_servers => true/1 permits SSRF to localhost/RFC1918/metadata endpoints."})

    proto, ln = find_kv("overwriteprotocol")
    if not proto or proto.lower() != "https":
        findings.append({"rule_id": "NC-TLS-001", "severity": "MEDIUM", "line": ln,
                         "message": "overwriteprotocol is not set to 'https' (risk of mixed-content / HTTP downgrade behind reverse proxy)."})

    cli_url, ln = find_kv("overwrite.cli.url")
    if cli_url and cli_url.lower().startswith("http://"):
        findings.append({"rule_id": "NC-TLS-002", "severity": "MEDIUM", "line": ln,
                         "message": f"overwrite.cli.url uses plaintext http:// ({cli_url})."})

    bf, ln = find_kv("auth.bruteforce.protection.enabled")
    if _is_php_falsy(bf):
        findings.append({"rule_id": "NC-AUTH-001", "severity": "HIGH", "line": ln,
                         "message": "auth.bruteforce.protection.enabled => false disables Nextcloud brute-force throttling."})

    for secret_key, rid in [("dbpassword", "NC-CRED-001"), ("mail_smtppassword", "NC-CRED-002")]:
        val, ln = find_kv(secret_key)
        if val is not None and val != "" and not val.startswith("getenv(") and len(val) < 12:
            findings.append({"rule_id": rid, "severity": "HIGH", "line": ln,
                             "message": f"{secret_key} is a weak short plaintext password (< 12 chars)."})

    return findings


def main():
    ap = argparse.ArgumentParser(description="Nextcloud config.php Security Auditor")
    ap.add_argument("path")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    args = ap.parse_args()
    findings = audit_nextcloud_config(Path(args.path).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("nextcloud-config-auditor", findings, args.path), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")


if __name__ == "__main__":
    main()
