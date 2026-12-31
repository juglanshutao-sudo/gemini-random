#!/usr/bin/env python3
"""DokuWiki (conf/local.php) Security & Hardening Auditor.

Parses PHP $conf[...] assignments (safely stripping /*...*/, //, and #
comments outside string literals) and audits against DokuWiki official
security recommendations and OWASP web hardening baselines.
"""
from __future__ import annotations

import argparse
import json
import re
from urllib.parse import urlparse
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
WEAK_HASHES = {"md5", "sha1", "smd5", "ssha", "crypt", "mysql", "my411"}


def strip_php_comments(text: str) -> str:
    """Strip /* ... */, //..., and #... comments without corrupting quoted strings."""
    out: List[str] = []
    i = 0
    n = len(text)
    in_str: str | None = None
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == in_str:
                in_str = None
            i += 1
        else:
            if ch in ("'", '"'):
                in_str = ch
                out.append(ch)
                i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "*":
                end = text.find("*/", i + 2)
                i = n if end == -1 else end + 2
            elif (ch == "/" and i + 1 < n and text[i + 1] == "/") or ch == "#":
                end = text.find("\n", i)
                i = n if end == -1 else end
            else:
                out.append(ch)
                i += 1
    return "".join(out)


def parse_dokuwiki_php(text: str) -> Dict[str, str]:
    """Extract $conf['key'] = value; and nested $conf['a']['b'] = value; pairs (quote-aware)."""
    cleaned = strip_php_comments(text)
    cfg: Dict[str, str] = {}
    lhs_pat = re.compile(r"\$conf\s*((?:\[\s*['\"][A-Za-z0-9_.-]+['\"]\s*\])+)\s*=")
    pos = 0
    n = len(cleaned)
    while pos < n:
        m = lhs_pat.search(cleaned, pos)
        if not m:
            break
        keys = re.findall(r"\[\s*['\"]([A-Za-z0-9_.-]+)['\"]\s*\]", m.group(1))
        full_key = ".".join(keys)
        i = m.end()
        in_str: str | None = None
        val_chars: List[str] = []
        while i < n:
            ch = cleaned[i]
            if in_str:
                if ch == "\\" and i + 1 < n:
                    val_chars.append(ch)
                    val_chars.append(cleaned[i + 1])
                    i += 2
                    continue
                if ch == in_str:
                    in_str = None
                val_chars.append(ch)
                i += 1
            else:
                if ch in ("'", '"'):
                    in_str = ch
                    val_chars.append(ch)
                    i += 1
                elif ch == ";":
                    i += 1
                    break
                else:
                    val_chars.append(ch)
                    i += 1
        raw_val = "".join(val_chars).strip()
        if len(raw_val) >= 2 and raw_val[0] == raw_val[-1] and raw_val[0] in ("'", '"'):
            raw_val = raw_val[1:-1].replace(r"\'", "'").replace(r'\"', '"').replace(r"\\", "\\")
        cfg[full_key] = raw_val
        pos = i
    return cfg


def _is_truthy(val: str | None, default: bool = False) -> bool:
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


def audit_config(cfg: Dict[str, str]) -> List[Finding]:
    findings: List[Finding] = []

    # DKW-001: Raw HTML / PHP execution in wiki pages (XSS / RCE)
    if _is_truthy(cfg.get("htmlok"), default=False):
        findings.append(Finding(
            "DKW-001", "CRITICAL", "htmlok",
            "$conf['htmlok'] = 1 allows raw HTML/JavaScript inside wiki pages, enabling Stored XSS against admins.",
            "Set $conf['htmlok'] = 0 immediately.",
        ))
    if _is_truthy(cfg.get("phpok"), default=False):
        findings.append(Finding(
            "DKW-002", "CRITICAL", "phpok",
            "$conf['phpok'] = 1 allows arbitrary PHP execution inside wiki pages (direct RCE).",
            "Set $conf['phpok'] = 0 immediately.",
        ))

    # DKW-003: ACL disabled
    if "useacl" in cfg and not _is_truthy(cfg.get("useacl"), default=True):
        findings.append(Finding(
            "DKW-003", "CRITICAL", "useacl",
            "$conf['useacl'] = 0 disables Access Control Lists; all visitors get full edit rights.",
            "Enable ACLs with $conf['useacl'] = 1 and define @admin superuser.",
        ))

    # DKW-004: Debug mode enabled
    if _is_truthy(cfg.get("allowdebug"), default=False):
        findings.append(Finding(
            "DKW-004", "HIGH", "allowdebug",
            "$conf['allowdebug'] = 1 exposes PHP environment, paths, and internal state via ?do=debug.",
            "Set $conf['allowdebug'] = 0 in production.",
        ))

    # DKW-005: Weak password hashing algorithm
    passcrypt = cfg.get("passcrypt", "").strip().lower()
    if passcrypt in WEAK_HASHES:
        findings.append(Finding(
            "DKW-005", "HIGH", "passcrypt",
            f"$conf['passcrypt'] = '{passcrypt}' uses a legacy weak hash algorithm vulnerable to fast offline cracking.",
            "Use $conf['passcrypt'] = 'bcrypt' (or 'argon2id').",
        ))

    # DKW-006: Secure cookie flag disabled
    if "securecookie" in cfg and not _is_truthy(cfg.get("securecookie"), default=True):
        findings.append(Finding(
            "DKW-006", "HIGH", "securecookie",
            "$conf['securecookie'] = 0 permits session cookies to be transmitted over unencrypted HTTP.",
            "Serve DokuWiki over HTTPS and set $conf['securecookie'] = 1.",
        ))

    # DKW-007: XML-RPC / Remote API enabled without restriction
    if _is_truthy(cfg.get("remote"), default=False):
        remote_tokens = {tok.strip().lower() for tok in cfg.get("remoteuser", "").split(",") if tok.strip()}
        if not remote_tokens or bool(remote_tokens & {"@all", "@user", "*", "!!not set!!"}):
            findings.append(Finding(
                "DKW-007", "HIGH", "remote/remoteuser",
                "Remote API ($conf['remote'] = 1) is enabled without restricting $conf['remoteuser'].",
                "Set $conf['remote'] = 0 if unused, or restrict $conf['remoteuser'] to '@admin' or a dedicated group.",
            ))

    # DKW-008: Open self-registration enabled
    disableactions = [a.strip().lower() for a in cfg.get("disableactions", "").split(",") if a.strip()]
    if "register" not in disableactions and _is_truthy(cfg.get("openregister"), default=True):
        if "openregister" in cfg or "disableactions" in cfg:
            findings.append(Finding(
                "DKW-008", "MEDIUM", "disableactions/openregister",
                "Self-registration is not disabled; untrusted users can create accounts.",
                "Add 'register' to $conf['disableactions'] = 'register' for private wikis.",
            ))

    # DKW-009: Plaintext baseurl
    baseurl = cfg.get("baseurl", "").strip()
    parsed_base = urlparse(baseurl)
    base_host = (parsed_base.hostname or "").lower()
    if parsed_base.scheme.lower() == "http" and base_host not in {"localhost", "127.0.0.1", "::1"}:
        findings.append(Finding(
            "DKW-009", "HIGH", "baseurl",
            f"$conf['baseurl'] uses plaintext HTTP ('{cfg.get('baseurl')}').",
            "Use an https:// URL for $conf['baseurl'].",
        ))

    # DKW-010: Over-broad superuser
    superuser = cfg.get("superuser", "").strip()
    super_tokens = {tok.strip().lower() for tok in superuser.split(",") if tok.strip()}
    if bool(super_tokens & {"@all", "@user", "*"}):
        findings.append(Finding(
            "DKW-010", "CRITICAL", "superuser",
            f"$conf['superuser'] = '{superuser}' grants full administrator privileges to every user.",
            "Restrict $conf['superuser'] to '@admin' or specific admin usernames.",
        ))

    # DKW-011: Inline frame embedding / clickjacking or update check leakage
    if _is_truthy(cfg.get("savedir_public"), default=False):
        findings.append(Finding(
            "DKW-011", "HIGH", "savedir_public",
            "Data directory is marked publicly web-accessible.",
            "Move $conf['savedir'] outside the web root or block access via web server rules.",
        ))

    if _is_truthy(cfg.get("send404"), default=True) is False and "send404" in cfg:
        findings.append(Finding(
            "DKW-012", "LOW", "send404",
            "$conf['send404'] = 0 returns HTTP 200 for nonexistent pages, aiding soft-404 enumeration.",
            "Set $conf['send404'] = 1.",
        ))

    findings.sort(key=lambda f: (SEVERITY_ORDER.get(f.severity, 9), f.rule_id))
    return findings


def summarize(findings: List[Finding]) -> Dict[str, object]:
    counts = {s: 0 for s in SEVERITY_ORDER}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    score = max(
        0,
        100 - counts["CRITICAL"] * 25 - counts["HIGH"] * 12 - counts["MEDIUM"] * 6 - counts["LOW"] * 2,
    )
    return {
        "total_findings": len(findings),
        "severity_counts": counts,
        "security_score": score,
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> Tuple[bool, str]:
    insecure_php = """<?php
    /* Multi-line comment:
       $conf['htmlok'] = 0; // ignored!
    */
    $conf['title'] = 'Corp Wiki';
    $conf['htmlok'] = 1; // XSS risk
    $conf['phpok'] = 1;  # RCE risk
    $conf['useacl'] = 0;
    $conf['superuser'] = '@ALL';
    $conf['allowdebug'] = 1;
    $conf['passcrypt'] = 'md5';
    $conf['securecookie'] = 0;
    $conf['remote'] = 1;
    $conf['remoteuser'] = '@ALL';
    $conf['disableactions'] = 'check';
    $conf['baseurl'] = 'http://wiki.example.com';
    """
    hardened_php = """<?php
    // $conf['phpok'] = 1; commented out!
    # $conf['htmlok'] = 1; commented out!
    /* $conf['useacl'] = 0; */
    $conf['title'] = 'Corp Wiki // Not a comment';
    $conf['htmlok'] = 0;
    $conf['phpok'] = 0;
    $conf['useacl'] = 1;
    $conf['superuser'] = '@admin';
    $conf['allowdebug'] = 0;
    $conf['passcrypt'] = 'bcrypt';
    $conf['securecookie'] = 1;
    $conf['remote'] = 0;
    $conf['disableactions'] = 'register';
    $conf['baseurl'] = 'https://wiki.example.com';
    """
    f_bad = audit_config(parse_dokuwiki_php(insecure_php))
    f_good = audit_config(parse_dokuwiki_php(hardened_php))
    bad_ids = {f.rule_id for f in f_bad}
    expected = {"DKW-001", "DKW-002", "DKW-003", "DKW-004", "DKW-005", "DKW-006", "DKW-007", "DKW-008", "DKW-009", "DKW-010"}
    assert expected.issubset(bad_ids), f"Missing rules: {expected - bad_ids}"
    assert len(f_good) == 0, f"Hardened PHP config had findings: {f_good}"
    parsed_good = parse_dokuwiki_php(hardened_php)
    assert parsed_good.get("title") == "Corp Wiki // Not a comment", "String literal with // was corrupted"
    return True, f"PASS (insecure={len(f_bad)} findings, hardened=0, comment_stripping_safe=True)"


def main() -> int:
    ap = argparse.ArgumentParser(description="DokuWiki local.php Security Auditor")
    ap.add_argument("config_path", nargs="?", help="Path to conf/local.php")
    ap.add_argument("--json", action="store_true", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()

    if args.self_test:
        ok, msg = run_self_test()
        print(msg)
        return 0 if ok else 1
    if not args.config_path:
        ap.error("Provide config_path or --self-test")

    findings = audit_config(parse_dokuwiki_php(Path(args.config_path).read_text(encoding="utf-8")))
    report = summarize(findings)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"DokuWiki Security Score: {report['security_score']}/100 ({report['total_findings']} findings)")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message}\n  Fix: {f.remediation}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
