#!/usr/bin/env python3
"""MediaWiki LocalSettings.php Security Auditor (gem102z8--p07).

Strips PHP single-line (//, #) and block (/* ... */) comments while preserving
quoted string literals (including escaped quotes and # inside passwords), then
audits critical MediaWiki security directives ($wgSecretKey, $wgUpgradeKey,
$wgRawHtml, debug flags, DB TLS/creds, uploads, group permissions, HTTPS, CORS).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", ""}
DANGEROUS_EXTS = {"php", "phtml", "php5", "phar", "svg", "html", "htm", "js", "exe", "sh", "cgi"}
WEAK_KEY_MARKERS = {"changeme", "secret", "example", "00000000", "12345678"}
SEVERITY_WEIGHTS = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 7, "LOW": 3}


@dataclass
class Finding:
    rule_id: str
    severity: str
    directive: str
    message: str
    remediation: str
    line: Optional[int] = None


def strip_php_comments(src: str) -> str:
    """Remove //, #, and /* ... */ comments outside PHP single/double quotes, keeping newlines."""
    out: List[str] = []
    i = 0
    n = len(src)
    in_single = False
    in_double = False
    while i < n:
        ch = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if in_single:
            out.append(ch)
            if ch == "\\" and nxt in ("'", "\\"):
                out.append(nxt)
                i += 2
                continue
            if ch == "'":
                in_single = False
            i += 1
        elif in_double:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(nxt)
                i += 2
                continue
            if ch == '"':
                in_double = False
            i += 1
        else:
            if ch == "'":
                in_single = True
                out.append(ch)
                i += 1
            elif ch == '"':
                in_double = True
                out.append(ch)
                i += 1
            elif ch == "/" and nxt == "/":
                i += 2
                while i < n and src[i] != "\n":
                    i += 1
            elif ch == "#":
                i += 1
                while i < n and src[i] != "\n":
                    i += 1
            elif ch == "/" and nxt == "*":
                i += 2
                while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                    if src[i] == "\n":
                        out.append("\n")
                    i += 1
                i += 2
            else:
                out.append(ch)
                i += 1
    return "".join(out)


def _unquote(expr: str) -> str:
    s = expr.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        return s[1:-1]
    return s


def _parse_bool(expr: str) -> Optional[bool]:
    s = expr.strip().lower()
    if s in {"true", "1"}:
        return True
    if s in {"false", "0"}:
        return False
    return None


def _is_env_expr(expr: str) -> bool:
    s = expr.strip()
    return bool(re.match(r"^(getenv\s*\(|\$_ENV\s*\[|\$_SERVER\s*\[)", s))


def parse_localsettings(src: str) -> Tuple[Dict[str, str], Dict[str, int], Dict[Tuple[str, str], Tuple[bool, int]], List[str]]:
    clean = strip_php_comments(src)
    simple: Dict[str, str] = {}
    lines: Dict[str, int] = {}
    perms: Dict[Tuple[str, str], Tuple[bool, int]] = {}
    extra_exts: List[str] = []

    assign_re = re.compile(r"^\s*(\$wg[A-Za-z0-9_]+)\s*=\s*(.+?)\s*;\s*$", re.S)
    perm_re = re.compile(r"^\s*\$wgGroupPermissions\s*\[\s*['\"]([^'\"]+)['\"]\s*\]\s*\[\s*['\"]([^'\"]+)['\"]\s*\]\s*=\s*(.+?)\s*;\s*$", re.S)
    ext_push_re = re.compile(r"^\s*\$wgFileExtensions\s*\[\s*\]\s*=\s*['\"]([^'\"]+)['\"]\s*;\s*$", re.S)

    def _iter_php_stmts(src: str):
        buf, quote, esc, start_line, cur_line = [], None, False, 1, 1
        for ch in src:
            if not buf and ch.isspace():
                if ch == "\n":
                    cur_line += 1
                start_line = cur_line
                continue
            buf.append(ch)
            if ch == "\n":
                cur_line += 1
            if quote:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == quote:
                    quote = None
            else:
                if ch in ("'", '"'):
                    quote = ch
                elif ch == ";":
                    yield start_line, "".join(buf)
                    buf = []
                    start_line = cur_line

    for lineno, line in _iter_php_stmts(clean):
        m_perm = perm_re.match(line)
        if m_perm:
            b = _parse_bool(m_perm.group(3))
            if b is not None:
                perms[(m_perm.group(1), m_perm.group(2).lower())] = (b, lineno)
            continue
        m_ext = ext_push_re.match(line)
        if m_ext:
            extra_exts.append(m_ext.group(1).lower())
            continue
        m = assign_re.match(line)
        if m:
            simple[m.group(1)] = m.group(2).strip()
            lines[m.group(1)] = lineno
    return simple, lines, perms, extra_exts


def audit_localsettings(src: str) -> Dict[str, object]:
    simple, lines, perms, extra_exts = parse_localsettings(src)
    findings: List[Finding] = []

    def add(rule_id: str, severity: str, directive: str, msg: str, rem: str, line: Optional[int] = None) -> None:
        findings.append(
            Finding(
                rule_id=rule_id,
                severity=severity,
                directive=directive,
                message=msg,
                remediation=rem,
                line=line if line is not None else lines.get(directive),
            )
        )

    # MW-001: $wgSecretKey & $wgUpgradeKey
    sk = simple.get("$wgSecretKey")
    if not sk:
        add("MW-001", "CRITICAL", "$wgSecretKey", "$wgSecretKey is missing.", "Set a 64-hex-char random secret via getenv('MW_SECRET_KEY').")
    elif not _is_env_expr(sk):
        raw_sk = _unquote(sk)
        if len(raw_sk) < 64 or any(m in raw_sk.lower() for m in WEAK_KEY_MARKERS):
            add("MW-001", "CRITICAL", "$wgSecretKey", "$wgSecretKey is weak (<64 chars) or placeholder.", "Generate 256-bit hex secret and inject via getenv().")
    if "$wgUpgradeKey" in simple and _unquote(simple["$wgUpgradeKey"]):
        add("MW-001", "HIGH", "$wgUpgradeKey", "$wgUpgradeKey is left active in production LocalSettings.php.", "Remove or unset $wgUpgradeKey after completing upgrades.")

    # MW-002: Debug / error disclosure flags
    for dbg in ("$wgShowExceptionDetails", "$wgShowDBErrorBacktrace", "$wgShowSQLErrors", "$wgDebugToolbar"):
        if _parse_bool(simple.get(dbg, "")) is True:
            add("MW-002", "CRITICAL", dbg, f"{dbg} = true leaks stack traces or SQL internals to visitors.", f"Set {dbg} = false in production.")

    # MW-003: $wgRawHtml (Stored XSS)
    if _parse_bool(simple.get("$wgRawHtml", "")) is True:
        add("MW-003", "CRITICAL", "$wgRawHtml", "$wgRawHtml = true allows arbitrary unescaped HTML/JS (Stored XSS).", "Set $wgRawHtml = false; use sanctioned parser extensions instead.")

    # MW-004: DB credentials & TLS
    db_pw = simple.get("$wgDBpassword", "")
    if db_pw and not _is_env_expr(db_pw) and _unquote(db_pw):
        add("MW-004", "HIGH", "$wgDBpassword", "$wgDBpassword is hardcoded in plaintext.", "Load $wgDBpassword = getenv('MW_DB_PASSWORD'); from environment.")
    db_srv = _unquote(simple.get("$wgDBserver", "localhost")).lower()
    if db_srv and db_srv not in LOOPBACK_HOSTS and not db_srv.startswith("127."):
        if _parse_bool(simple.get("$wgDBssl", "")) is not True:
            add("MW-004", "HIGH", "$wgDBssl", f"Remote DB server '{db_srv}' lacks $wgDBssl = true.", "Enable $wgDBssl = true and verify CA certificates.")

    # MW-005: Uploads & dangerous extensions
    if _parse_bool(simple.get("$wgEnableUploads", "")) is True:
        exts = list(extra_exts)
        if "$wgFileExtensions" in simple:
            exts.extend(x.lower() for x in re.findall(r"['\"]([A-Za-z0-9_+-]+)['\"]", simple["$wgFileExtensions"]))
        bad_exts = sorted(set(exts) & DANGEROUS_EXTS)
        if bad_exts:
            add("MW-005", "HIGH", "$wgFileExtensions", f"Uploads allow dangerous/active extensions: {bad_exts}.", "Remove active script/SVG/HTML extensions from $wgFileExtensions.")
        if _parse_bool(simple.get("$wgStrictFileExtensions", "")) is False or _parse_bool(simple.get("$wgCheckFileExtensions", "")) is False:
            add("MW-005", "HIGH", "$wgStrictFileExtensions", "File extension enforcement is disabled while uploads are enabled.", "Keep $wgStrictFileExtensions = true and $wgCheckFileExtensions = true.")

    # MW-006: Anonymous group permissions
    for right in ("import", "editinterface", "siteadmin", "userrights"):
        val = perms.get(("*", right))
        if val and val[0] is True:
            add("MW-006", "CRITICAL", f"$wgGroupPermissions['*']['{right}']", f"Anonymous users ('*') are granted privileged right '{right}'.", f"Revoke $wgGroupPermissions['*']['{right}'] = false.", line=val[1])

    # MW-007: HTTPS & Cookie security
    srv = _unquote(simple.get("$wgServer", ""))
    if srv:
        try:
            u = urlparse(srv)
            if u.scheme == "http" and (u.hostname or "").lower() not in LOOPBACK_HOSTS:
                add("MW-007", "MEDIUM", "$wgServer", f"$wgServer uses plaintext HTTP ('{srv}').", "Serve MediaWiki over https:// and enable $wgForceHTTPS = true.")
        except ValueError:
            pass
    if _parse_bool(simple.get("$wgCookieSecure", "")) is False:
        add("MW-007", "MEDIUM", "$wgCookieSecure", "$wgCookieSecure = false allows session cookies over unencrypted HTTP.", "Set $wgCookieSecure = true.")

    # MW-008: Cross-site AJAX wildcard
    cors = simple.get("$wgCrossSiteAJAXdomains", "")
    if "'*'" in cors or '"*"' in cors:
        add("MW-008", "HIGH", "$wgCrossSiteAJAXdomains", "$wgCrossSiteAJAXdomains contains wildcard '*', allowing cross-origin authenticated API reads.", "Restrict $wgCrossSiteAJAXdomains to trusted wiki domains only.")

    penalty = sum(SEVERITY_WEIGHTS.get(f.severity, 0) for f in findings)
    score = max(0, 100 - penalty)
    risk = "LOW"
    for sev in ("CRITICAL", "HIGH", "MEDIUM"):
        if any(f.severity == sev for f in findings):
            risk = sev
            break
    return {"score": score, "risk_level": risk, "finding_count": len(findings), "findings": [asdict(f) for f in findings]}


def run_self_test() -> None:
    insecure = r"""<?php
$wgServer = "http://wiki.example.com";
$wgDBserver = "db.example.com";
$wgDBpassword = "hardcoded#password"; // inline comment
$wgSecretKey = "changeme123";
$wgUpgradeKey = "abc123def456";
$wgShowExceptionDetails = true;
$wgRawHtml = true;
$wgEnableUploads = true;
$wgFileExtensions[] = 'svg';
$wgFileExtensions[] = 'php';
$wgStrictFileExtensions = false;
$wgGroupPermissions['*']['editinterface'] = true;
$wgCookieSecure = false;
$wgCrossSiteAJAXdomains = [ '*' ];
"""
    r_bad = audit_localsettings(insecure)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    for exp in ("MW-001", "MW-002", "MW-003", "MW-004", "MW-005", "MW-006", "MW-007", "MW-008"):
        assert exp in ids, f"Missing {exp}: {ids}"

    hardened = r"""<?php
// $wgRawHtml = true;  <-- commented out must NOT trigger
/* $wgShowExceptionDetails = true; */
# $wgGroupPermissions['*']['editinterface'] = true;
$wgServer = "https://wiki.example.com";
$wgForceHTTPS = true;
$wgCookieSecure = true;
$wgDBserver = "db.example.com";
$wgDBssl = true;
$wgDBpassword = getenv('MW_DB_PASSWORD');
$wgSecretKey = getenv('MW_SECRET_KEY');
$wgShowExceptionDetails = false;
$wgRawHtml = false;
$wgEnableUploads = true;
$wgFileExtensions = [ 'png', 'jpg', 'webp', 'pdf' ];
$wgStrictFileExtensions = true;
$wgCrossSiteAJAXdomains = [ 'commons.example.com' ];
"""
    r_good = audit_localsettings(hardened)
    assert r_good["finding_count"] == 0 and r_good["score"] == 100, f"Hardened failed: {r_good}"

    print(
        f"MEDIAWIKI_AUDIT_SELF_TEST PASS | insecure_findings={r_bad['finding_count']} "
        f"| hardened_score={r_good['score']} | comment_trap=OK"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit MediaWiki LocalSettings.php for security misconfigurations.")
    ap.add_argument("config_file", nargs="?", help="Path to LocalSettings.php")
    ap.add_argument("--json", action="store_true", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in test suite")
    args = ap.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.config_file:
        ap.error("Provide LocalSettings.php path or --self-test.")

    report = audit_localsettings(Path(args.config_file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"MediaWiki Security Score: {report['score']}/100 ({report['risk_level']})")
        for f in report["findings"]:
            loc = f" (line {f['line']})" if f["line"] else ""
            print(f"  [{f['severity']}] {f['rule_id']} {f['directive']}{loc}: {f['message']}")
    return 1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in report["findings"]) else 0


if __name__ == "__main__":
    sys.exit(main())
