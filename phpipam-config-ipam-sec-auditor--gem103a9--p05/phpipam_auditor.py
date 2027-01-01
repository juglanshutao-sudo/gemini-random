#!/usr/bin/env python3
"""phpIPAM config.php Security & Hardening Auditor (CLI + library)."""
import argparse, json, re, sys
from dataclasses import dataclass, asdict
from typing import List, Dict

@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str
    remediation: str

WEAK_PASSWORDS = {"ipamadmin", "phpipamadmin", "password", "123456", "admin", "root", "changeme", ""}

def _strip_php_comments(text: str) -> List[tuple]:
    lines = []
    cur = []
    lineno = 1
    in_block = False
    in_sq = False
    in_dq = False
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if in_block:
            if ch == "*" and nxt == "/":
                in_block = False
                i += 2
                continue
            if ch == "\n":
                lines.append((lineno, "".join(cur).strip()))
                cur = []
                lineno += 1
            i += 1
            continue
        if in_sq:
            cur.append(ch)
            if ch == "\\" and nxt in ("'", "\\"):
                cur.append(nxt)
                i += 2
                continue
            if ch == "'":
                in_sq = False
            elif ch == "\n":
                lines.append((lineno, "".join(cur[:-1]).strip()))
                cur = []
                lineno += 1
            i += 1
            continue
        if in_dq:
            cur.append(ch)
            if ch == "\\" and i + 1 < n:
                cur.append(nxt)
                i += 2
                continue
            if ch == '"':
                in_dq = False
            elif ch == "\n":
                lines.append((lineno, "".join(cur[:-1]).strip()))
                cur = []
                lineno += 1
            i += 1
            continue
        # Normal code state
        if ch == "\n":
            lines.append((lineno, "".join(cur).strip()))
            cur = []
            lineno += 1
            i += 1
        elif ch == "/" and nxt == "*":
            in_block = True
            i += 2
        elif (ch == "/" and nxt == "/") or ch == "#":
            # Skip until newline
            while i < n and text[i] != "\n":
                i += 1
        elif ch == "'":
            in_sq = True
            cur.append(ch)
            i += 1
        elif ch == '"':
            in_dq = True
            cur.append(ch)
            i += 1
        else:
            cur.append(ch)
            i += 1
    if cur or text.endswith("\n"):
        lines.append((lineno, "".join(cur).strip()))
    return lines

def audit_phpipam_config(content: str) -> Dict:
    findings: List[Finding] = []
    seen = {}
    for lineno, line in _strip_php_comments(content):
        if not line:
            continue
        # $debugging = true;
        m = re.search(r"\$debugging\s*=\s*(true|false|1|0)\s*;", line, re.I)
        if m:
            seen["debugging"] = (lineno, m.group(1).lower())
            if m.group(1).lower() in ("true", "1"):
                findings.append(Finding(
                    "PHPIPAM-001", "HIGH", lineno,
                    "Debugging mode is enabled ($debugging = true), exposing stack traces and SQL errors.",
                    "Set $debugging = false; in production config.php."
                ))

        # $api_allow_unsafe = true;
        m = re.search(r"\$api_allow_unsafe\s*=\s*(true|false|1|0)\s*;", line, re.I)
        if m:
            seen["api_allow_unsafe"] = (lineno, m.group(1).lower())
            if m.group(1).lower() in ("true", "1"):
                findings.append(Finding(
                    "PHPIPAM-002", "CRITICAL", lineno,
                    "Unsafe API access over plaintext HTTP is enabled ($api_allow_unsafe = true).",
                    "Set $api_allow_unsafe = false; and enforce HTTPS/TLS for all API traffic."
                ))

        # $db['pass']
        m = re.search(r"""\$db\[[\x27"]pass[\x27"]\]\s*=\s*[\x27"]([^\x27"]*)[\x27"]\s*;""", line)
        if m:
            pw = m.group(1)
            seen["db_pass"] = (lineno, pw)
            if pw.lower() in WEAK_PASSWORDS or len(pw) < 12:
                findings.append(Finding(
                    "PHPIPAM-003", "CRITICAL", lineno,
                    f"Weak or default database password configured in $db['pass'] (len={len(pw)}).",
                    "Use a >=16-char high-entropy secret loaded via environment variable or secrets manager."
                ))

        # $db['ssl']
        m = re.search(r"""\$db\[[\x27"]ssl[\x27"]\]\s*=\s*(true|false|1|0)\s*;""", line, re.I)
        if m:
            seen["db_ssl"] = (lineno, m.group(1).lower())
            if m.group(1).lower() in ("false", "0"):
                findings.append(Finding(
                    "PHPIPAM-004", "HIGH", lineno,
                    "Database TLS/SSL encryption is explicitly disabled ($db['ssl'] = false).",
                    "Enable $db['ssl'] = true; and configure $db['ssl_ca'] with certificate verification."
                ))

        # $db['ssl_verify']
        m = re.search(r"""\$db\[[\x27"]ssl_verify[\x27"]\]\s*=\s*(true|false|1|0)\s*;""", line, re.I)
        if m:
            seen["db_ssl_verify"] = (lineno, m.group(1).lower())
            if m.group(1).lower() in ("false", "0"):
                findings.append(Finding(
                    "PHPIPAM-005", "HIGH", lineno,
                    "Database TLS certificate verification is disabled ($db['ssl_verify'] = false).",
                    "Set $db['ssl_verify'] = true; to prevent MITM attacks against MySQL/MariaDB."
                ))

        # $cookie_samesite
        m = re.search(r"""\$cookie_samesite\s*=\s*[\x27"]([^\x27"]*)[\x27"]\s*;""", line, re.I)
        if m:
            val = m.group(1)
            seen["cookie_samesite"] = (lineno, val)
            if val.lower() not in ("lax", "strict"):
                findings.append(Finding(
                    "PHPIPAM-006", "MEDIUM", lineno,
                    f"Weak session cookie SameSite policy: '{val}'.",
                    "Set $cookie_samesite = 'Strict'; (or 'Lax') to mitigate CSRF."
                ))

        # $allow_untested_php_versions
        m = re.search(r"\$allow_untested_php_versions\s*=\s*(true|false|1|0)\s*;", line, re.I)
        if m and m.group(1).lower() in ("true", "1"):
            findings.append(Finding(
                "PHPIPAM-007", "LOW", lineno,
                "Untested PHP runtime versions are permitted ($allow_untested_php_versions = true).",
                "Run a supported PHP version and set $allow_untested_php_versions = false;."
            ))

        # $api_crypt_encryption_library = 'mcrypt'
        m = re.search(r"""\$api_crypt_encryption_library\s*=\s*[\x27"]([^\x27"]+)[\x27"]\s*;""", line, re.I)
        if m and m.group(1).lower() == "mcrypt":
            findings.append(Finding(
                "PHPIPAM-008", "HIGH", lineno,
                "Deprecated 'mcrypt' library configured for API encryption.",
                "Switch $api_crypt_encryption_library = 'openssl';."
            ))

        # $proxy_enabled without auth or hardcoded proxy_pass
        m = re.search(r"\$proxy_enabled\s*=\s*(true|false|1|0)\s*;", line, re.I)
        if m and m.group(1).lower() in ("true", "1"):
            seen["proxy_enabled"] = (lineno, "true")
        m = re.search(r"""\$proxy_pass\s*=\s*[\x27"]([^\x27"]+)[\x27"]\s*;""", line)
        if m and m.group(1):
            findings.append(Finding(
                "PHPIPAM-009", "MEDIUM", lineno,
                "Hardcoded plaintext proxy password found in $proxy_pass.",
                "Inject proxy credentials via environment variables or protected secret files."
            ))

        # $db['host'] remote without ssl
        m = re.search(r"""\$db\[[\x27"]host[\x27"]\]\s*=\s*[\x27"]([^\x27"]+)[\x27"]\s*;""", line)
        if m:
            seen["db_host"] = (lineno, m.group(1))

    if "db_ssl" not in seen:
        findings.append(Finding(
            "PHPIPAM-010", "MEDIUM", 0,
            "Database SSL/TLS setting ($db['ssl']) is not configured.",
            "Explicitly set $db['ssl'] = true; and $db['ssl_verify'] = true;."
        ))
    if "cookie_samesite" not in seen:
        findings.append(Finding(
            "PHPIPAM-011", "LOW", 0,
            "Session cookie SameSite attribute ($cookie_samesite) is not explicitly set.",
            "Set $cookie_samesite = 'Strict'; or 'Lax'."
        ))

    weights = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    risk = min(100, sum(weights[f.severity] for f in findings))
    return {
        "score": max(0, 100 - risk),
        "risk_score": risk,
        "finding_count": len(findings),
        "findings": [asdict(f) for f in findings],
    }

def main():
    ap = argparse.ArgumentParser(description="Audit phpIPAM config.php for security misconfigurations.")
    ap.add_argument("file", help="Path to config.php")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    args = ap.parse_args()
    content = open(args.file, encoding="utf-8").read()
    res = audit_phpipam_config(content)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"phpIPAM Security Score: {res['score']}/100 ({res['finding_count']} findings)")
        for f in res["findings"]:
            print(f"  [{f['severity']}] {f['rule_id']} (L{f['line']}): {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)

if __name__ == "__main__":
    main()
