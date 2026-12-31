#!/usr/bin/env python3
"""Roundcube Webmail config.inc.php Security Auditor (P05 / gem75x9).

Parses PHP `$config['key'] = value;` assignments from Roundcube's `config.inc.php`
without executing PHP, checking 12 high-impact webmail security controls.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import unquote, urlparse


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    recommendation: str


SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}

WEAK_DES_KEYS = {
    "rcmail-!24ByteDESkey*Str",
    "roundcube-!24ByteDESkey*",
    "123456789012345678901234",
    "000000000000000000000000",
    "changeme",
    "secret",
}


def strip_php_comments(text: str) -> str:
    """Remove PHP //, #, and /* ... */ comments while respecting single/double quotes."""
    out: List[str] = []
    i = 0
    n = len(text)
    in_sq = False
    in_dq = False
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if in_sq:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(nxt)
                i += 2
                continue
            if ch == "'":
                in_sq = False
            i += 1
            continue
        if in_dq:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(nxt)
                i += 2
                continue
            if ch == '"':
                in_dq = False
            i += 1
            continue
        if ch == "'":
            in_sq = True
            out.append(ch)
            i += 1
        elif ch == '"':
            in_dq = True
            out.append(ch)
            i += 1
        elif ch == "/" and nxt == "/":
            i += 2
            while i < n and text[i] != "\n":
                i += 1
        elif ch == "#":
            i += 1
            while i < n and text[i] != "\n":
                i += 1
        elif ch == "/" and nxt == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _parse_php_scalar(raw: str) -> Any:
    s = raw.strip()
    if len(s) >= 2 and s[0] == "'" and s[-1] == "'":
        return s[1:-1].replace("\\'", "'").replace("\\\\", "\\")
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    low = s.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low == "null":
        return None
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if not inner:
            return []
        return [_parse_php_scalar(part) for part in inner.split(",") if part.strip()]
    m_arr = re.fullmatch(r"array\s*\((.*)\)", s, flags=re.IGNORECASE | re.DOTALL)
    if m_arr:
        inner = m_arr.group(1).strip()
        if not inner:
            return []
        return [_parse_php_scalar(part) for part in inner.split(",") if part.strip()]
    return s


def parse_roundcube_config(text: str) -> Dict[str, Any]:
    """Extract `$config['key'] = value;` assignments with quote-aware semicolon scanning."""
    cleaned = strip_php_comments(text)
    cfg: Dict[str, Any] = {}
    lhs_pat = re.compile(r"\$config\s*\[\s*(['\"])([A-Za-z0-9_]+)\1\s*\]\s*=\s*")
    pos = 0
    n = len(cleaned)
    while pos < n:
        m = lhs_pat.search(cleaned, pos)
        if not m:
            break
        key = m.group(2)
        i = m.end()
        in_sq = False
        in_dq = False
        val_start = i
        while i < n:
            ch = cleaned[i]
            if in_sq:
                if ch == "\\" and i + 1 < n:
                    i += 2
                    continue
                if ch == "'":
                    in_sq = False
                i += 1
            elif in_dq:
                if ch == "\\" and i + 1 < n:
                    i += 2
                    continue
                if ch == '"':
                    in_dq = False
                i += 1
            else:
                if ch == "'":
                    in_sq = True
                    i += 1
                elif ch == '"':
                    in_dq = True
                    i += 1
                elif ch == ";":
                    break
                else:
                    i += 1
        cfg[key] = _parse_php_scalar(cleaned[val_start:i])
        pos = i + 1
    return cfg


def _is_weak_secret(val: str) -> bool:
    if len(val) < 24:
        return True
    if val in WEAK_DES_KEYS:
        return True
    if len(set(val)) < 8:
        return True
    return False


def audit_roundcube(text: str) -> Dict[str, Any]:
    cfg = parse_roundcube_config(text)
    findings: List[Finding] = []

    # RC-001: des_key strength
    des_key = cfg.get("des_key")
    if not isinstance(des_key, str) or _is_weak_secret(des_key):
        findings.append(
            Finding(
                "RC-001",
                "CRITICAL",
                "des_key",
                "des_key is missing, default, shorter than 24 characters, or low-entropy.",
                "Generate a cryptographically random 24+ character des_key and keep it outside version control.",
            )
        )

    # RC-002: enable_installer must be false
    if cfg.get("enable_installer") is True:
        findings.append(
            Finding(
                "RC-002",
                "CRITICAL",
                "enable_installer",
                "Web installer is enabled ($config['enable_installer'] = true), allowing remote config exposure.",
                "Set $config['enable_installer'] = false and delete the installer/ directory in production.",
            )
        )

    # RC-003: force_https
    if cfg.get("force_https") is not True:
        findings.append(
            Finding(
                "RC-003",
                "HIGH",
                "force_https",
                "force_https is not enabled; session cookies and credentials may be sent over plaintext HTTP.",
                "Set $config['force_https'] = true behind a TLS-terminating reverse proxy.",
            )
        )

    # RC-004: use_https
    if cfg.get("use_https") is not True:
        findings.append(
            Finding(
                "RC-004",
                "MEDIUM",
                "use_https",
                "use_https is not explicitly set to true; generated absolute URLs may downgrade to HTTP.",
                "Set $config['use_https'] = true.",
            )
        )

    # RC-005: imap_host / default_host TLS
    imap_host = cfg.get("imap_host", cfg.get("default_host", ""))
    imap_hosts = imap_host if isinstance(imap_host, list) else [imap_host]
    for h in imap_hosts:
        if isinstance(h, str) and h:
            low = h.lower()
            if not (low.startswith("ssl://") or low.startswith("tls://")):
                findings.append(
                    Finding(
                        "RC-005",
                        "HIGH",
                        "imap_host",
                        f"IMAP host '{h}' does not enforce ssl:// or tls:// transport encryption.",
                        "Use 'ssl://imap.example.com:993' or 'tls://imap.example.com:143'.",
                    )
                )
                break

    # RC-006: smtp_host / smtp_server TLS (string or array)
    smtp_host = cfg.get("smtp_host", cfg.get("smtp_server", ""))
    smtp_hosts = smtp_host if isinstance(smtp_host, list) else ([smtp_host] if smtp_host else [])
    for sh in smtp_hosts:
        if isinstance(sh, str) and sh:
            low = sh.lower()
            if not (low.startswith("ssl://") or low.startswith("tls://")):
                findings.append(
                    Finding(
                        "RC-006",
                        "HIGH",
                        "smtp_host",
                        f"SMTP host '{sh}' does not enforce ssl:// or tls:// transport encryption.",
                        "Use 'tls://smtp.example.com:587' or 'ssl://smtp.example.com:465'.",
                    )
                )
                break

    # RC-007: db_dsnw plaintext/weak password or missing (percent-decoded)
    db_dsnw = cfg.get("db_dsnw", "")
    if isinstance(db_dsnw, str) and db_dsnw:
        parsed = urlparse(db_dsnw)
        db_pw = unquote(parsed.password or "")
        if parsed.scheme in ("mysql", "pgsql", "mysqli") and (
            not db_pw or db_pw.lower() in {"pass", "password", "roundcube", "root", "admin", "123456"}
        ):
            findings.append(
                Finding(
                    "RC-007",
                    "HIGH",
                    "db_dsnw",
                    "Database DSN uses an empty or default/weak password.",
                    "Use a strong unique database password and restrict DB user privileges.",
                )
            )

    # RC-008: ip_check disabled
    if cfg.get("ip_check") is not True:
        findings.append(
            Finding(
                "RC-008",
                "MEDIUM",
                "ip_check",
                "Session IP binding ($config['ip_check']) is not enabled, increasing session hijacking risk.",
                "Set $config['ip_check'] = true unless users frequently roam across mobile NAT IPs.",
            )
        )

    # RC-009: session_samesite
    samesite = str(cfg.get("session_samesite", "")).strip()
    if samesite not in {"Strict", "Lax"}:
        findings.append(
            Finding(
                "RC-009",
                "MEDIUM",
                "session_samesite",
                f"session_samesite is '{samesite or 'unset'}'; CSRF protection is weakened.",
                "Set $config['session_samesite'] = 'Strict' (or 'Lax' if SSO redirects require it).",
            )
        )

    # RC-010: debug / sql_debug / imap_debug / smtp_debug / ldap_debug (avoid Python True == 1 trap)
    def _debug_on(v: Any) -> bool:
        if isinstance(v, bool):
            return v is True
        if isinstance(v, int):
            return v > 1
        return False

    debug_keys = [k for k in ("debug_level", "sql_debug", "imap_debug", "smtp_debug", "ldap_debug") if _debug_on(cfg.get(k))]
    if debug_keys:
        findings.append(
            Finding(
                "RC-010",
                "MEDIUM",
                ",".join(debug_keys),
                f"Verbose debugging is enabled ({', '.join(debug_keys)}), risking credential or mail leakage in logs/UI.",
                "Set debug_level = 1 and disable sql_debug/imap_debug/smtp_debug in production.",
            )
        )

    # RC-011: x_frame_options
    xfo = cfg.get("x_frame_options")
    if xfo is False or (isinstance(xfo, str) and xfo.lower() not in {"sameorigin", "deny"}):
        findings.append(
            Finding(
                "RC-011",
                "MEDIUM",
                "x_frame_options",
                f"x_frame_options is weakened ({xfo!r}), exposing webmail to clickjacking.",
                "Set $config['x_frame_options'] = 'sameorigin' or 'deny'.",
            )
        )

    # RC-012: session_lifetime excessively long (> 60 min)
    lifetime = cfg.get("session_lifetime")
    if isinstance(lifetime, int) and lifetime > 60:
        findings.append(
            Finding(
                "RC-012",
                "LOW",
                "session_lifetime",
                f"session_lifetime is {lifetime} minutes (> 60 min), extending exposure of unattended sessions.",
                "Keep $config['session_lifetime'] between 10 and 30 minutes.",
            )
        )

    score = max(0, 100 - sum(SEVERITY_PENALTY[f.severity] for f in findings))
    return {
        "tool": "roundcube-config-webmail-sec-auditor",
        "score": score,
        "findings_count": len(findings),
        "parsed_keys": sorted(cfg.keys()),
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> int:
    vulnerable = """<?php
    // Vulnerable Roundcube config
    $config['db_dsnw'] = 'mysql://roundcube:password@localhost/roundcubemail';
    $config['imap_host'] = 'imap.example.com:143';
    $config['smtp_host'] = 'smtp.example.com:25';
    $config['des_key'] = 'rcmail-!24ByteDESkey*Str';
    $config['enable_installer'] = true;
    $config['force_https'] = false;
    $config['use_https'] = false;
    $config['ip_check'] = false;
    $config['session_samesite'] = 'None';
    $config['debug_level'] = 4;
    $config['imap_debug'] = true;
    $config['x_frame_options'] = false;
    $config['session_lifetime'] = 240;
    """
    hardened = """<?php
    /* Hardened Roundcube config
       $config['enable_installer'] = true; // commented out!
    */
    $config['db_dsnw'] = 'pgsql://rc_prod:K9vQ2mZ8Lp4xW7nR3tY6@127.0.0.1/roundcube';
    $config['imap_host'] = 'ssl://imap.example.com:993';
    $config['smtp_host'] = 'tls://smtp.example.com:587';
    $config['des_key'] = 'X7#kP9!mQ2@vL5$nR8%tY3^zW6';
    $config['enable_installer'] = false;
    $config['force_https'] = true;
    $config['use_https'] = true;
    $config['ip_check'] = true;
    $config['session_samesite'] = 'Strict';
    $config['debug_level'] = 1;
    $config['x_frame_options'] = 'sameorigin';
    $config['session_lifetime'] = 20;
    """
    res_v = audit_roundcube(vulnerable)
    res_h = audit_roundcube(hardened)
    assert res_v["findings_count"] == 12, f"Expected 12 findings, got {res_v['findings_count']}"
    assert res_v["score"] == 0, f"Expected score 0, got {res_v['score']}"
    assert res_h["findings_count"] == 0, f"Expected 0 findings, got {res_h['findings']}"
    assert res_h["score"] == 100, f"Expected score 100, got {res_h['score']}"
    print(f"SELF-TEST PASS: vulnerable={res_v['findings_count']} findings (score={res_v['score']}), hardened={res_h['findings_count']} findings (score={res_h['score']})")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Roundcube Webmail config.inc.php security posture.")
    parser.add_argument("config_file", nargs="?", help="Path to config.inc.php")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-test")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()
    if not args.config_file:
        parser.error("Provide a config.inc.php path or --self-test")

    text = Path(args.config_file).read_text(encoding="utf-8")
    report = audit_roundcube(text)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Roundcube Security Score: {report['score']}/100 ({report['findings_count']} findings)")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
    return 0 if report["findings_count"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
