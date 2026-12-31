#!/usr/bin/env python3
"""
YOURLS URL Shortener Security Configuration Auditor (yourls-config-shortener-sec-auditor--gem67p1--p10)
Audits YOURLS `user/config.php` and `.env` configurations for public admin exposure,
weak/default YOURLS_COOKIEKEY, plaintext passwords in $yourls_user_passwords,
debug mode, HTTP site URL, weak DB credentials, default table prefix, and excessive cookie lifetime.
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


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


def _strip_php_comments(text: str) -> str:
    out: List[str] = []
    i = 0
    n = len(text)
    in_quote: Optional[str] = None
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
            continue
        if ch in ("'", '"'):
            in_quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            i = n if end == -1 else end + 2
            continue
        if (ch == "/" and i + 1 < n and text[i + 1] == "/") or ch == "#":
            nl = text.find("\n", i)
            i = n if nl == -1 else nl
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _unquote(raw: str) -> str:
    val = raw.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        q = val[0]
        inner = val[1:-1]
        if q == '"':
            inner = inner.replace('\\"', '"').replace("\\\\", "\\")
        else:
            inner = inner.replace("\\'", "'").replace("\\\\", "\\")
        return inner
    return val


def parse_dotenv(text: str) -> Dict[str, str]:
    cfg: Dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        key, rhs = line.split("=", 1)
        key = key.strip()
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", key):
            continue
        rhs = rhs.strip()
        if rhs and rhs[0] in ("'", '"'):
            q = rhs[0]
            buf: List[str] = []
            i = 1
            while i < len(rhs):
                ch = rhs[i]
                if ch == "\\" and i + 1 < len(rhs):
                    buf.append(rhs[i + 1])
                    i += 2
                    continue
                if ch == q:
                    break
                buf.append(ch)
                i += 1
            val = "".join(buf)
        else:
            val = re.split(r"\s+#", rhs, maxsplit=1)[0].strip()
        cfg[key] = val
    return cfg


def parse_yourls_config(text: str, filename: str = "") -> Tuple[Dict[str, str], Dict[str, str]]:
    """Return (defines_dict, user_passwords_dict)."""
    users: Dict[str, str] = {}
    cleaned = _strip_php_comments(text)
    if filename.endswith(".php") or "<?php" in text or "define(" in cleaned:
        cfg: Dict[str, str] = {}
        pat = re.compile(
            r"""define\s*\(\s*(['"])([A-Za-z0-9_]+)\1\s*,\s*('(?:\\.|[^'])*'|"(?:\\.|[^"])*"|[^)]*?)\s*\)\s*;""",
            re.DOTALL,
        )
        for m in pat.finditer(cleaned):
            key = m.group(2).strip()
            if key not in cfg:  # PHP define() ignores subsequent redefinitions
                cfg[key] = _unquote(m.group(3))
        # Parse $yourls_user_passwords = array( 'u' => 'p', ... ); or [ ... ];
        up_match = re.search(
            r"""\$yourls_user_passwords\s*=\s*(?:array\s*\(|\[)((?:'(?:\\.|[^'])*'|"(?:\\.|[^"])*"|[^)\]])*?)(?:\)|\])\s*;""",
            cleaned,
            re.DOTALL | re.IGNORECASE,
        )
        if up_match:
            body = up_match.group(1)
            pair_pat = re.compile(
                r"""('(?:\\.|[^'])*'|"(?:\\.|[^"])*")\s*=>\s*('(?:\\.|[^'])*'|"(?:\\.|[^"])*")"""
            )
            for pm in pair_pat.finditer(body):
                users[_unquote(pm.group(1))] = _unquote(pm.group(2))
        return cfg, users

    env_cfg = parse_dotenv(text)
    if "YOURLS_USER" in env_cfg and "YOURLS_PASS" in env_cfg:
        users[env_cfg["YOURLS_USER"]] = env_cfg["YOURLS_PASS"]
    return env_cfg, users

def _is_truthy(val: Optional[str]) -> bool:
    return (val or "").strip().lower() in ("true", "1", "yes", "on")


def _is_falsy(val: Optional[str]) -> bool:
    return (val or "").strip().lower() in ("false", "0", "no", "off")


def _is_local_host(host: Optional[str]) -> bool:
    if not host:
        return True
    h = host.strip().lower().strip("[]")
    return h in ("localhost", "127.0.0.1", "::1", "mysql", "mariadb", "db") or h.endswith(".local")


def _is_hashed_password(pw: str) -> bool:
    if pw.startswith("phpass:"):
        return len(pw) >= 20
    if pw.startswith(("$2y$", "$2a$", "$2b$")):
        return len(pw) >= 50
    if pw.startswith(("$P$", "$H$", "$argon2")):
        return len(pw) >= 20
    return False


def audit_config(cfg: Dict[str, str], users: Dict[str, str]) -> List[Finding]:
    findings: List[Finding] = []

    # YOURLS-001: Public admin panel
    if _is_falsy(cfg.get("YOURLS_PRIVATE")):
        findings.append(
            Finding(
                rule_id="YOURLS-001",
                severity="CRITICAL",
                key="YOURLS_PRIVATE",
                message="YOURLS_PRIVATE is false, allowing unauthenticated visitors to access the admin dashboard and shorten/edit links.",
                remediation="Set define('YOURLS_PRIVATE', true); for private URL shortener administration.",
            )
        )

    # YOURLS-002: Weak or default YOURLS_COOKIEKEY
    ck = cfg.get("YOURLS_COOKIEKEY", "").strip()
    if not ck or "modify this text" in ck.lower() or len(ck) < 32 or len(set(ck)) < 10:
        findings.append(
            Finding(
                rule_id="YOURLS-002",
                severity="CRITICAL",
                key="YOURLS_COOKIEKEY",
                message="YOURLS_COOKIEKEY is missing, default, or weak (<32 chars), enabling authentication cookie forgery.",
                remediation="Generate a random >=48-character string for YOURLS_COOKIEKEY (e.g., via yourls.org/cookie or `openssl rand -base64 48`).",
            )
        )

    # YOURLS-003: Plaintext or default passwords in $yourls_user_passwords
    plaintext_users = [u for u, pw in users.items() if not _is_hashed_password(pw)]
    if plaintext_users:
        findings.append(
            Finding(
                rule_id="YOURLS-003",
                severity="CRITICAL",
                key="$yourls_user_passwords",
                message=f"Plaintext password(s) detected for user(s): {', '.join(plaintext_users)}.",
                remediation="Replace plaintext passwords with phpass/bcrypt hashes (`phpass:$2y$...`) and keep YOURLS_NO_HASH_PASSWORD disabled.",
            )
        )

    # YOURLS-004: YOURLS_DEBUG enabled
    if _is_truthy(cfg.get("YOURLS_DEBUG")):
        findings.append(
            Finding(
                rule_id="YOURLS-004",
                severity="HIGH",
                key="YOURLS_DEBUG",
                message="YOURLS_DEBUG is true, leaking internal SQL queries, server paths, and PHP warnings.",
                remediation="Set define('YOURLS_DEBUG', false); in production.",
            )
        )

    # YOURLS-005: Plaintext HTTP YOURLS_SITE
    site = cfg.get("YOURLS_SITE", "").strip()
    if site:
        try:
            u = urlparse(site)
            if u.scheme.lower() == "http" and not _is_local_host(u.hostname):
                findings.append(
                    Finding(
                        rule_id="YOURLS-005",
                        severity="HIGH",
                        key="YOURLS_SITE",
                        message=f"YOURLS_SITE '{site}' uses plaintext HTTP on a public/remote host, exposing admin sessions and API signatures.",
                        remediation="Serve YOURLS over HTTPS and update YOURLS_SITE to 'https://...'.",
                    )
                )
        except ValueError:
            findings.append(
                Finding(
                    rule_id="YOURLS-005",
                    severity="MEDIUM",
                    key="YOURLS_SITE",
                    message=f"YOURLS_SITE '{site}' is malformed.",
                    remediation="Provide a valid HTTPS origin for YOURLS_SITE.",
                )
            )

    # YOURLS-006: Weak DB password or root DB user
    db_pass = cfg.get("YOURLS_DB_PASS", "")
    weak_pws = {"", "password", "yourls", "root", "secret", "changeme", "mysecretpassword"}
    if db_pass.lower() in weak_pws or len(db_pass) < 12:
        findings.append(
            Finding(
                rule_id="YOURLS-006",
                severity="HIGH",
                key="YOURLS_DB_PASS",
                message="YOURLS_DB_PASS is empty, default, or shorter than 12 characters.",
                remediation="Use a dedicated database user with a >=16-character randomly generated password.",
            )
        )
    if cfg.get("YOURLS_DB_USER", "").strip().lower() == "root":
        findings.append(
            Finding(
                rule_id="YOURLS-007",
                severity="MEDIUM",
                key="YOURLS_DB_USER",
                message="YOURLS_DB_USER is set to 'root', granting excessive database privileges.",
                remediation="Create a least-privilege database user restricted to the YOURLS database only.",
            )
        )

    # YOURLS-008: YOURLS_NO_HASH_PASSWORD enabled
    if _is_truthy(cfg.get("YOURLS_NO_HASH_PASSWORD")):
        findings.append(
            Finding(
                rule_id="YOURLS-008",
                severity="HIGH",
                key="YOURLS_NO_HASH_PASSWORD",
                message="YOURLS_NO_HASH_PASSWORD is true, preventing YOURLS from automatically hashing plaintext passwords.",
                remediation="Remove or set YOURLS_NO_HASH_PASSWORD to false.",
            )
        )

    # YOURLS-009: Default DB prefix
    if cfg.get("YOURLS_DB_PREFIX", "").strip() == "yourls_":
        findings.append(
            Finding(
                rule_id="YOURLS-009",
                severity="LOW",
                key="YOURLS_DB_PREFIX",
                message="YOURLS_DB_PREFIX uses the default 'yourls_' prefix.",
                remediation="Consider a custom table prefix on shared database instances.",
            )
        )

    # YOURLS-010: Excessive cookie lifetime (> 30 days)
    cl_raw = cfg.get("YOURLS_COOKIE_LIFE", "").strip()
    if cl_raw:
        # Safely evaluate simple integer or multiplication expression like 60*60*24*365
        parts = [p.strip() for p in cl_raw.split("*")]
        if parts and all(p.isdigit() for p in parts):
            secs = 1
            for part in parts:
                secs *= int(part)
            if secs > 60 * 60 * 24 * 30:
                findings.append(
                    Finding(
                        rule_id="YOURLS-010",
                        severity="LOW",
                        key="YOURLS_COOKIE_LIFE",
                        message=f"YOURLS_COOKIE_LIFE ({secs}s ≈ {secs // 86400} days) exceeds 30 days, extending stolen-cookie exposure.",
                        remediation="Reduce YOURLS_COOKIE_LIFE to <= 7–30 days (e.g., 60*60*24*7).",
                    )
                )

    return findings


def compute_score(findings: List[Finding]) -> Tuple[int, str]:
    penalties = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 7, "LOW": 3}
    score = max(0, 100 - sum(penalties.get(f.severity, 5) for f in findings))
    grade = "A" if score >= 90 else "B" if score >= 75 else "C" if score >= 55 else "D" if score >= 35 else "F"
    return score, grade


def run_self_test() -> int:
    insecure_php = """<?php
    // define('YOURLS_PRIVATE', true);
    define('YOURLS_DB_USER', 'root');
    define('YOURLS_DB_PASS', 'yourls');
    define('YOURLS_DB_PREFIX', 'yourls_');
    define('YOURLS_SITE', 'http://sho.rt');
    define('YOURLS_PRIVATE', false);
    define('YOURLS_COOKIEKEY', 'modify this text with something random');
    define('YOURLS_DEBUG', true);
    define('YOURLS_NO_HASH_PASSWORD', true);
    define('YOURLS_COOKIE_LIFE', 60*60*24*365);
    $yourls_user_passwords = array(
        'admin' => 'password123',
    );
    """
    cfg_bad, users_bad = parse_yourls_config(insecure_php, "config.php")
    f_bad = audit_config(cfg_bad, users_bad)
    ids = {f.rule_id for f in f_bad}
    expected = {f"YOURLS-{i:03d}" for i in range(1, 11)}
    assert expected == ids, f"Diff: missing={expected - ids}, extra={ids - expected}"

    hardened_php = """<?php
    define('YOURLS_DB_USER', 'yourls_app');
    define('YOURLS_DB_PASS', 'R4nd0m!Str0ngDbP@ss99');
    define('YOURLS_DB_PREFIX', 'yls_9a2f_');
    define('YOURLS_SITE', 'https://sho.rt');
    define('YOURLS_PRIVATE', true);
    define('YOURLS_COOKIEKEY', 'k9M3pQ7vW2xZ8bN4jL6tR1yF5hC0dG9sA4eU2iO7');
    define('YOURLS_DEBUG', false);
    define('YOURLS_COOKIE_LIFE', 60*60*24*7);
    $yourls_user_passwords = [
        'admin' => 'phpass:$2y$10$abcdefghijklmnopqrstuv1234567890123456789012345678901',
    ];
    """
    cfg_good, users_good = parse_yourls_config(hardened_php, "config.php")
    f_good = audit_config(cfg_good, users_good)
    assert len(f_good) == 0, f"Hardened config flagged: {f_good}"

    print(f"SELF-TEST PASS: insecure={len(f_bad)} findings, hardened={len(f_good)}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="YOURLS config.php / .env security auditor")
    parser.add_argument("--config", type=Path, help="Path to YOURLS user/config.php or .env")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()
    if not args.config:
        parser.error("Provide --config <path> or --self-test")

    text = args.config.read_text(encoding="utf-8", errors="replace")
    cfg, users = parse_yourls_config(text, args.config.name)
    findings = audit_config(cfg, users)
    score, grade = compute_score(findings)

    if args.format == "json":
        print(json.dumps({"score": score, "grade": grade, "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"YOURLS Security Audit — Score: {score}/100 (Grade {grade}) | Findings: {len(findings)}")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message}\n  -> Fix: {f.remediation}")

    if args.strict and any(f.severity in ("CRITICAL", "HIGH") for f in findings):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
