"""Offline Apache CouchDB local.ini Hardening Auditor V2 (CVE-2026-147205 / CVE-2026-147198 / CVE-2026-147197)."""

import argparse
import json
import re
import sys
from pathlib import Path


import ipaddress
import urllib.parse


def parse_version(raw: str):
    """Parse semver distinguishing true prereleases (rc/alpha/beta/pre/dev/M1) from distro patch suffixes (-1, -1ubuntu1)."""
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?(?:([-_~]?)([A-Za-z0-9.]+))?", raw.strip())
    if not m:
        return None
    maj, mn = int(m.group(1)), int(m.group(2))
    pat = int(m.group(3)) if m.group(3) is not None else 0
    sep, suffix = m.group(4) or "", (m.group(5) or "").lower()
    is_pre = False
    if suffix:
        if sep == "~" or re.match(r"^(rc|alpha|beta|pre|dev|m\d+|snapshot)", suffix):
            is_pre = True
    return (maj, mn, pat, is_pre)


def ver_lt(v, target: tuple[int, int, int]) -> bool:
    maj, mn, pat, is_pre = v
    core = (maj, mn, pat)
    return core < target or (core == target and is_pre)


def strip_inline_comment(line: str, markers: str = "#;") -> str:
    in_sq = False
    in_dq = False
    esc = False
    out = []
    for ch in line:
        if esc:
            out.append(ch)
            esc = False
            continue
        if ch == "\\" and (in_sq or in_dq):
            out.append(ch)
            esc = True
            continue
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
    s = unquote(val).strip().lower()
    if not s:
        return False
    for tok in re.split(r"[\s,]+", s):
        if tok in ("*", "0.0.0.0", "::", "[::]", ":::"):
            return True
        host = tok
        if host.startswith("[") and "]" in host:
            host = host[1:host.index("]")]
        elif host.count(":") == 1 and not host.startswith(":"):
            host = host.split(":", 1)[0]
        if "/" in host:
            try:
                net = ipaddress.ip_network(host, strict=False)
                if net.prefixlen == 0:
                    return True
            except ValueError:
                pass
            continue
        try:
            if ipaddress.ip_address(host).is_unspecified:
                return True
        except ValueError:
            pass
    return False


def to_sarif(tool_name: str, filepath: str, findings: list[dict]) -> dict:
    lvl_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    sev_score = {"CRITICAL": "9.5", "HIGH": "8.0", "MEDIUM": "5.5", "LOW": "3.0"}
    rules_seen = {}
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules_seen:
            rules_seen[rid] = {
                "id": rid,
                "shortDescription": {"text": f["title"]},
                "properties": {"security-severity": sev_score.get(f["severity"], "5.0")},
            }
    uri = urllib.parse.quote(filepath.replace("\\", "/"), safe="/:")
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(rules_seen.values())}},
            "results": [
                {
                    "ruleId": f["rule_id"],
                    "level": lvl_map.get(f["severity"], "warning"),
                    "message": {"text": f"{f['title']}: {f['detail']}"},
                    "locations": [{
                        "physicalLocation": {
                            "artifactLocation": {"uri": uri},
                            "region": {"startLine": max(1, int(f.get("line", 1)))}
                        }
                    }],
                }
                for f in findings
            ],
        }],
    }



def _is_valid_couch_hash(s: str) -> bool:
    if re.match(r"^-pbkdf2-[0-9a-fA-F]{16,},[^,\s]+,\d+$", s):
        return True
    if re.match(r"^-hashed-[0-9a-fA-F]{16,},[^,\s]+$", s):
        return True
    return False


def audit_couchdb(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    section = ""
    kv: dict[tuple[str, str], tuple[str, int]] = {}

    for lineno, raw in enumerate(text.splitlines(), 1):
        if not version_override:
            m = re.match(r"^\s*[;#]\s*couchdb[_-]?version\s*[:=]\s*([0-9]+\.[0-9]+(?:\.[0-9]+)?(?:[-_~]?[A-Za-z0-9.]+)?)", raw, re.I)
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

    req_chttpd = kv.get(("chttpd", "require_valid_user"), ("false", 1))
    req_auth = kv.get(("chttpd_auth", "require_valid_user"), ("false", 1))
    if req_chttpd[0].lower() != "true" and req_auth[0].lower() != "true":
        findings.append({
            "rule_id": "COUCHDB-UNAUTH-ACCESS",
            "severity": "HIGH",
            "line": req_chttpd[1],
            "title": "require_valid_user is not enforced",
            "detail": "Set [chttpd] or [chttpd_auth] require_valid_user = true.",
        })

    max_http, max_ln = kv.get(("chttpd", "max_http_request_size"), ("4294967296", 1))
    try:
        mval = int(max_http)
        if mval <= 0 or mval > 67108864:
            findings.append({
                "rule_id": "COUCHDB-LARGE-HTTP-LIMIT",
                "severity": "MEDIUM",
                "line": max_ln,
                "title": "Excessive or invalid max_http_request_size (amplifies CVE-2026-147205 gzip DoS)",
                "detail": f"max_http_request_size={max_http} (must be in 1..67108864 bytes).",
            })
    except ValueError:
        findings.append({
            "rule_id": "COUCHDB-LARGE-HTTP-LIMIT",
            "severity": "MEDIUM",
            "line": max_ln,
            "title": "Non-integer or unbounded max_http_request_size",
            "detail": f"max_http_request_size='{max_http}' is not a bounded integer limit.",
        })

    for (sec, k), (val, ln) in kv.items():
        if sec == "admins":
            s = val.strip()
            if not _is_valid_couch_hash(s):
                findings.append({
                    "rule_id": "COUCHDB-PLAINTEXT-ADMIN",
                    "severity": "HIGH",
                    "line": ln,
                    "title": "Plaintext or malformed admin password hash in [admins]",
                    "detail": f"Admin '{k}' password is not a valid PBKDF2/hashed entry.",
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
