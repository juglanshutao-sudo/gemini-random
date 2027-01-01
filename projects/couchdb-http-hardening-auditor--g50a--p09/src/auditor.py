"""Offline Apache CouchDB local.ini Hardening Auditor (CVE-2026-147205 / CVE-2026-147198 / CVE-2026-147197)."""

import argparse
import json
import re
import sys
from pathlib import Path


def parse_version(raw: str):
    """Parse semver with prerelease flag: (major, minor, patch, is_prerelease)."""
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?(?:[-_]([A-Za-z0-9.]+))?", raw.strip())
    if not m:
        return None
    maj, mn = int(m.group(1)), int(m.group(2))
    pat = int(m.group(3)) if m.group(3) is not None else 0
    is_pre = bool(m.group(4))
    return (maj, mn, pat, is_pre)


def ver_lt(v, target: tuple[int, int, int]) -> bool:
    """True if v < target; prerelease on exact target (e.g., 3.5.4-rc1) counts as < 3.5.4."""
    maj, mn, pat, is_pre = v
    core = (maj, mn, pat)
    if core < target:
        return True
    if core == target and is_pre:
        return True
    return False


def strip_inline_comment(line: str, markers: str = "#;") -> str:
    in_sq = False
    in_dq = False
    out = []
    for ch in line:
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
    s = unquote(val).lower().strip()
    return bool(re.search(r"(^|[\s,:])(0\.0\.0\.0|\*|\[::\]|\[::0\]|:::|::0?($|[:/\s]))", s))


def to_sarif(tool_name: str, filepath: str, findings: list[dict]) -> dict:
    lvl_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0"}},
            "results": [
                {
                    "ruleId": f["rule_id"],
                    "level": lvl_map.get(f["severity"], "warning"),
                    "message": {"text": f"{f['title']}: {f['detail']}"},
                    "locations": [{
                        "physicalLocation": {
                            "artifactLocation": {"uri": filepath},
                            "region": {"startLine": max(1, int(f.get("line", 1)))}
                        }
                    }],
                }
                for f in findings
            ],
        }],
    }



def audit_couchdb(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    section = ""
    kv: dict[tuple[str, str], tuple[str, int]] = {}

    for lineno, raw in enumerate(text.splitlines(), 1):
        if not ver_str:
            m = re.search(r"couchdb[_\s-]*version\s*[:=]\s*([0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.]+)?)", raw, re.I)
            if m:
                ver_str = m.group(1)
        cleaned = strip_inline_comment(raw, ";#")
        if not cleaned:
            continue
        msec = re.match(r"^\[(.+)\]$", cleaned)
        if msec:
            section = msec.group(1).strip().lower()
            continue
        if "=" in cleaned:
            k, v = cleaned.split("=", 1)
            kv[(section, k.strip().lower())] = (unquote(v), lineno)

    if ver_str:
        v = parse_version(ver_str)
        if v and ver_lt(v, (3, 5, 4)):
            findings.append({
                "rule_id": "COUCHDB-CVE-2026-147205-147198",
                "severity": "CRITICAL",
                "line": 1,
                "title": "Vulnerable Apache CouchDB release (CVE-2026-147205 gzip DoS / CVE-2026-147198 RCE / CVE-2026-147197 SSRF)",
                "detail": f"Detected CouchDB {ver_str} (<= 3.5.3); upgrade to >= 3.5.4.",
            })

    bind_val, bind_ln = kv.get(("chttpd", "bind_address"), kv.get(("httpd", "bind_address"), ("127.0.0.1", 1)))
    if is_wildcard_bind(bind_val):
        findings.append({
            "rule_id": "COUCHDB-WILDCARD-BIND",
            "severity": "HIGH",
            "line": bind_ln,
            "title": "CouchDB HTTP interface bound to wildcard address",
            "detail": f"bind_address='{bind_val}' exposes HTTP layer to untrusted networks.",
        })

    req_user, req_ln = kv.get(("chttpd", "require_valid_user"), ("false", 1))
    if req_user.lower() != "true":
        findings.append({
            "rule_id": "COUCHDB-UNAUTH-ACCESS",
            "severity": "HIGH",
            "line": req_ln,
            "title": "require_valid_user is not enforced",
            "detail": "Set [chttpd] require_valid_user = true to block unauthenticated HTTP/replication exposure.",
        })

    max_http, max_ln = kv.get(("chttpd", "max_http_request_size"), ("4294967296", 1))
    try:
        if int(max_http) > 67108864:
            findings.append({
                "rule_id": "COUCHDB-LARGE-HTTP-LIMIT",
                "severity": "MEDIUM",
                "line": max_ln,
                "title": "Excessive max_http_request_size (amplifies CVE-2026-147205 gzip DoS)",
                "detail": f"max_http_request_size={max_http} (> 64 MiB).",
            })
    except ValueError:
        pass

    for (sec, k), (val, ln) in kv.items():
        if sec == "admins":
            s = val.strip()
            if not s.startswith("-pbkdf2-") and not s.startswith("-hashed-"):
                findings.append({
                    "rule_id": "COUCHDB-PLAINTEXT-ADMIN",
                    "severity": "HIGH",
                    "line": ln,
                    "title": "Plaintext admin password in [admins]",
                    "detail": f"Admin '{k}' password is not PBKDF2-hashed.",
                })
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="Apache CouchDB local.ini Hardening Auditor")
    ap.add_argument("config", help="Path to local.ini")
    ap.add_argument("--version", default=None)
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    args = ap.parse_args()
    text = Path(args.config).read_text(encoding="utf-8")
    findings = audit_couchdb(text, args.version)
    out = to_sarif("couchdb-http-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings, "count": len(findings)}
    print(json.dumps(out, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
