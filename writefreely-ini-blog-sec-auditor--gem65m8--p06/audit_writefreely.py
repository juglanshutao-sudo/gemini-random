#!/usr/bin/env python3
"""WriteFreely (config.ini) Self-Hosted Blog Security Auditor.

Audits WriteFreely INI configuration files for open registration abuse,
cleartext HTTP / exposed bind interfaces without TLS, weak database
credentials, federation/public timeline leakage on private instances,
and overly permissive username/blog limits.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

SEVERITY_ORDER = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "INFO": 0}
WEAK_PASSWORDS = {
    "", "password", "changeme", "writefreely", "123456", "admin", "root",
    "secret", "test", "default", "example",
}
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", ""}


@dataclass
class Finding:
    rule_id: str
    severity: str
    section: str
    key: str
    message: str
    remediation: str
    line: int = 0


def parse_ini_text(text: str) -> Tuple[Dict[str, Dict[str, Tuple[str, int]]], List[Finding]]:
    """Parse WriteFreely config.ini preserving section names, values, and line numbers."""
    data: Dict[str, Dict[str, Tuple[str, int]]] = {}
    findings: List[Finding] = []
    section = "DEFAULT"
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip().lower()
            data.setdefault(section, {})
            continue
        if "=" not in line:
            findings.append(Finding(
                "WF-PARSE-001", "LOW", section, "SYNTAX",
                f"Malformed INI line {lineno} missing '='.",
                "Fix or comment out malformed configuration lines.", lineno,
            ))
            continue
        key, val = line.split("=", 1)
        key = key.strip().lower()
        val = val.strip()
        if val and val[0] in ('"', "'"):
            q = val[0]
            i, out = 1, []
            while i < len(val):
                if val[i] == "\\" and q == '"' and i + 1 < len(val):
                    out.append(val[i + 1]); i += 2; continue
                if val[i] == q:
                    break
                out.append(val[i]); i += 1
            val = "".join(out)
        else:
            m = re.search(r"\s+[#;]", val)
            if m:
                val = val[:m.start()].strip()
        sec_map = data.setdefault(section, {})
        if key in sec_map:
            findings.append(Finding(
                "WF-PARSE-002", "LOW", section, key,
                f"Duplicate key '{key}' in [{section}] at line {lineno}.",
                "Remove duplicate INI keys.", lineno,
            ))
        sec_map[key] = (val, lineno)
    return data, findings


def _get(data: Dict[str, Dict[str, Tuple[str, int]]], sec: str, key: str) -> Tuple[str, int]:
    return data.get(sec, {}).get(key, ("", 0))


def _normalize_host(val: str) -> str:
    h = val.strip().lower()
    if h.startswith("["):
        end = h.find("]")
        if end != -1:
            return h[1:end]
    if h.count(":") == 1:
        host_part, port_part = h.rsplit(":", 1)
        if port_part.isdigit():
            return host_part
    return h


def _as_bool(val: str) -> Optional[bool]:
    v = val.strip().lower()
    if v in {"true", "1", "yes", "on"}:
        return True
    if v in {"false", "0", "no", "off"}:
        return False
    return None


def audit_ini(text: str) -> List[Finding]:
    cfg, findings = parse_ini_text(text)

    # 1. Server bind & TLS checks
    bind, bind_ln = _get(cfg, "server", "bind")
    autocert, _ = _get(cfg, "server", "autocert")
    tls_cert, _ = _get(cfg, "server", "tls_cert_path")
    tls_key, _ = _get(cfg, "server", "tls_key_path")
    has_tls = (_as_bool(autocert) is True) or (bool(tls_cert) and bool(tls_key))

    if bind and _normalize_host(bind) not in LOOPBACK_HOSTS and not has_tls:
        findings.append(Finding(
            "WF-NET-001", "HIGH", "server", "bind",
            f"Server binds to non-loopback address '{bind}' without TLS (autocert/tls_cert_path).",
            "Bind to localhost behind a TLS reverse proxy, or enable autocert / tls_cert_path.",
            bind_ln,
        ))
    if bool(tls_cert) ^ bool(tls_key):
        findings.append(Finding(
            "WF-NET-002", "HIGH", "server", "tls_cert_path",
            "Only one of tls_cert_path / tls_key_path is configured.",
            "Configure both tls_cert_path and tls_key_path together.",
            _get(cfg, "server", "tls_cert_path")[1] or _get(cfg, "server", "tls_key_path")[1],
        ))

    # 2. App host HTTPS check
    host, host_ln = _get(cfg, "app", "host")
    if host:
        try:
            up = urlparse(host)
        except ValueError:
            up = None
        if up and up.scheme == "http" and (up.hostname or "").lower() not in LOOPBACK_HOSTS:
            findings.append(Finding(
                "WF-NET-003", "HIGH", "app", "host",
                f"Public app host '{host}' uses cleartext HTTP.",
                "Set host = https://<your-domain> and enforce HTTPS.", host_ln,
            ))

    # 3. Database credentials & network exposure
    db_type, db_ln = _get(cfg, "database", "type")
    if db_type.lower() in {"mysql", "mariadb", "postgres", "postgresql"}:
        db_pwd, pwd_ln = _get(cfg, "database", "password")
        db_host, host_db_ln = _get(cfg, "database", "host")
        if not db_pwd or db_pwd.lower() in WEAK_PASSWORDS or len(db_pwd) < 12:
            findings.append(Finding(
                "WF-DB-001", "CRITICAL", "database", "password",
                f"Database ({db_type}) password is empty, default, or < 12 characters.",
                "Set a unique 16+ character database password.", pwd_ln or db_ln,
            ))
        if db_host and _normalize_host(db_host) not in LOOPBACK_HOSTS:
            db_tls, _ = _get(cfg, "database", "tls")
            if db_tls.lower() not in {"true", "preferred", "skip-verify", "custom", "require", "verify-full"}:
                findings.append(Finding(
                    "WF-DB-002", "HIGH", "database", "host",
                    f"Remote database host '{db_host}' does not explicitly enable TLS.",
                    "Enable database TLS or restrict database traffic to a private encrypted tunnel.",
                    host_db_ln,
                ))

    # 4. Open registration & multi-user abuse
    open_reg, open_reg_ln = _get(cfg, "app", "open_registration")
    single_user, su_ln = _get(cfg, "app", "single_user")
    if _as_bool(open_reg) is True:
        sev = "HIGH" if _as_bool(single_user) is False else "MEDIUM"
        findings.append(Finding(
            "WF-AUTH-001", sev, "app", "open_registration",
            "open_registration is enabled, allowing uninvited public account creation (spam risk).",
            "Set open_registration = false or gate signups with invite codes.", open_reg_ln,
        ))
    if _as_bool(open_reg) is True and _as_bool(single_user) is True:
        findings.append(Finding(
            "WF-AUTH-002", "MEDIUM", "app", "single_user",
            "Conflicting settings: both single_user=true and open_registration=true are set.",
            "Set open_registration = false on single-user instances.", su_ln,
        ))

    min_ulen, ulen_ln = _get(cfg, "app", "min_username_len")
    if min_ulen:
        try:
            if int(min_ulen) < 3:
                findings.append(Finding(
                    "WF-AUTH-003", "LOW", "app", "min_username_len",
                    f"min_username_len={min_ulen} permits 1-2 character usernames.",
                    "Set min_username_len >= 3.", ulen_ln,
                ))
        except ValueError:
            findings.append(Finding(
                "WF-AUTH-004", "LOW", "app", "min_username_len",
                f"min_username_len='{min_ulen}' is not a valid integer.",
                "Set min_username_len to an integer >= 3.", ulen_ln,
            ))

    # 5. Private instance vs public timeline / federation leakage
    private, priv_ln = _get(cfg, "app", "private")
    local_tl, tl_ln = _get(cfg, "app", "local_timeline")
    federation, fed_ln = _get(cfg, "app", "federation")
    if _as_bool(private) is True and _as_bool(local_tl) is True:
        findings.append(Finding(
            "WF-PRIV-001", "MEDIUM", "app", "local_timeline",
            "local_timeline=true is enabled on a private=true instance, exposing post metadata.",
            "Set local_timeline = false on private instances.", tl_ln or priv_ln,
        ))
    if _as_bool(private) is True and _as_bool(federation) is True:
        findings.append(Finding(
            "WF-PRIV-002", "MEDIUM", "app", "federation",
            "federation=true (ActivityPub) is enabled on a private=true instance.",
            "Set federation = false if posts must remain strictly private.", fed_ln or priv_ln,
        ))

    # 6. Resource abuse: max_blogs unlimited on open registration
    max_blogs, mb_ln = _get(cfg, "app", "max_blogs")
    if _as_bool(open_reg) is True and max_blogs:
        try:
            if int(max_blogs) == 0 or int(max_blogs) > 20:
                findings.append(Finding(
                    "WF-DOS-001", "MEDIUM", "app", "max_blogs",
                    f"max_blogs={max_blogs} allows excessive or unlimited blogs per user while open_registration=true.",
                    "Cap max_blogs (e.g. 1-5) when open registration is enabled.", mb_ln,
                ))
        except ValueError:
            pass

    findings.sort(key=lambda f: (-SEVERITY_ORDER.get(f.severity, 0), f.rule_id, f.line))
    return findings


def summarize(findings: List[Finding]) -> Dict[str, int]:
    counts = {k: 0 for k in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO")}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    return counts


def run_self_test() -> int:
    bad_ini = """
    [server]
    bind = 0.0.0.0
    autocert = false

    [database]
    type = mysql
    host = db.internal.example.com
    password = writefreely

    [app]
    host = http://blog.example.com
    single_user = false
    open_registration = true
    min_username_len = 1
    max_blogs = 0
    private = true
    local_timeline = true
    federation = true
    """
    bad = audit_ini(bad_ini)
    ids = {f.rule_id for f in bad}
    expected = {
        "WF-NET-001", "WF-NET-003", "WF-DB-001", "WF-DB-002",
        "WF-AUTH-001", "WF-AUTH-003", "WF-PRIV-001", "WF-PRIV-002", "WF-DOS-001",
    }
    assert not (expected - ids), f"Missing rules: {expected - ids}"

    good_ini = """
    [server]
    bind = 127.0.0.1
    autocert = false

    [database]
    type = mysql
    host = 127.0.0.1
    password = Str0ng!Blog#DbPass2026

    [app]
    host = https://blog.example.com
    single_user = true
    open_registration = false
    min_username_len = 3
    max_blogs = 3
    private = true
    local_timeline = false
    federation = false
    """
    good = audit_ini(good_ini)
    assert len(good) == 0, f"Expected 0 findings, got {good}"

    with tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False) as tf:
        tf.write(good_ini)
        path = tf.name
    try:
        with open(path, "r", encoding="utf-8") as fh:
            assert len(audit_ini(fh.read())) == 0
    finally:
        os.unlink(path)

    print(f"SELF-TEST PASS: bad_findings={len(bad)}, good_findings={len(good)}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Audit WriteFreely config.ini for security issues.")
    parser.add_argument("ini_file", nargs="?", help="Path to WriteFreely config.ini")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on MEDIUM/LOW findings")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-test suite")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()
    if not args.ini_file:
        parser.error("ini_file is required unless --self-test is specified.")

    with open(args.ini_file, "r", encoding="utf-8") as fh:
        findings = audit_ini(fh.read())
    counts = summarize(findings)

    if args.json:
        print(json.dumps({
            "file": args.ini_file,
            "summary": counts,
            "findings": [asdict(f) for f in findings],
        }, indent=2, ensure_ascii=False))
    else:
        print(f"WriteFreely Security Audit: {args.ini_file}")
        print(f"Summary: CRITICAL={counts['CRITICAL']} HIGH={counts['HIGH']} MEDIUM={counts['MEDIUM']} LOW={counts['LOW']}")
        for f in findings:
            loc = f" (line {f.line})" if f.line else ""
            print(f"  [{f.severity}] {f.rule_id} [{f.section}] {f.key}{loc}: {f.message}")
            print(f"      Fix: {f.remediation}")

    if counts["CRITICAL"] or counts["HIGH"]:
        return 2
    if args.strict and (counts["MEDIUM"] or counts["LOW"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
