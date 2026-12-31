#!/usr/bin/env python3
"""Matomo (config.ini.php) Self-Hosted Analytics Security Auditor.

Audits Matomo INI configuration files for missing force_ssl, disabled or
wildcard trusted_hosts[], weak/short salt, privileged or unencrypted remote
database connections, debug/screen logging leaks, and wildcard CORS domains.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Tuple

WEAK_PASSWORDS = {
    "",
    "matomo",
    "piwik",
    "password",
    "changeme",
    "secret",
    "root",
    "admin",
    "123456",
    "12345678",
    "default",
    "test",
}
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "db", "mysql", "mariadb"}
TRUTHY = {"1", "true", "yes", "on"}
FALSY = {"0", "false", "no", "off"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str
    line: int = 0


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq: Dict[str, int] = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())


def parse_ini_value(raw: str) -> str:
    raw = raw.strip()
    if not raw:
        return ""
    if raw[0] in ('"', "'"):
        quote = raw[0]
        out: List[str] = []
        i = 1
        while i < len(raw):
            ch = raw[i]
            if quote == '"' and ch == "\\" and i + 1 < len(raw):
                out.append(raw[i + 1])
                i += 2
                continue
            if ch == quote:
                break
            out.append(ch)
            i += 1
        return "".join(out)
    # Strip inline comment preceded by whitespace
    m = re.search(r"\s+[;#]", raw)
    if m:
        raw = raw[: m.start()]
    return raw.strip()


def parse_matomo_ini(text: str) -> Dict[str, Dict[str, List[Tuple[str, int]]]]:
    """Parses Matomo config.ini.php into {section_lower: {key_lower: [(val, lineno), ...]}}."""
    sections: Dict[str, Dict[str, List[Tuple[str, int]]]] = {}
    cur = "general"
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith(";") or line.startswith("#") or line.startswith("<?php") or line.startswith("?>"):
            continue
        sec_m = re.match(r"^\[([^\]]+)\](?:\s*[;#].*)?$", line)
        if sec_m:
            cur = sec_m.group(1).strip().lower()
            sections.setdefault(cur, {})
            continue
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip().lower()
        val = parse_ini_value(v)
        sections.setdefault(cur, {}).setdefault(k, []).append((val, lineno))
    return sections


def is_remote_host(host: str) -> bool:
    h = (host or "").strip().lower().strip("[]")
    if not h or h in LOCAL_HOSTS or h.startswith("127.") or h.endswith(".local"):
        return False
    return True


def audit_ini(cfg: Dict[str, Dict[str, List[Tuple[str, int]]]]) -> List[Finding]:
    findings: List[Finding] = []

    def get_one(sec: str, key: str) -> Tuple[str, int]:
        vals = cfg.get(sec.lower(), {}).get(key.lower(), [])
        return vals[-1] if vals else ("", 0)

    def get_list(sec: str, key: str) -> List[Tuple[str, int]]:
        return cfg.get(sec.lower(), {}).get(key.lower(), [])

    # 1. force_ssl
    force_ssl, ln = get_one("General", "force_ssl")
    if force_ssl.lower() not in TRUTHY:
        findings.append(
            Finding(
                rule_id="MATOMO-001",
                severity="HIGH",
                key="General.force_ssl",
                message=f"General.force_ssl is '{force_ssl or '<unset>'}'; Matomo admin and tracking sessions are not forced over HTTPS.",
                remediation="Set force_ssl = 1 under [General].",
                line=ln,
            )
        )

    # 2. trusted_hosts[] & enable_trusted_host_check
    th_check, ln_thc = get_one("General", "enable_trusted_host_check")
    if th_check.lower() in FALSY:
        findings.append(
            Finding(
                rule_id="MATOMO-002",
                severity="CRITICAL",
                key="General.enable_trusted_host_check",
                message="enable_trusted_host_check = 0 disables Host-header injection protection.",
                remediation="Remove enable_trusted_host_check = 0 (keep enabled) and list exact domains in trusted_hosts[].",
                line=ln_thc,
            )
        )
    trusted_hosts = get_list("General", "trusted_hosts[]")
    if not trusted_hosts:
        findings.append(
            Finding(
                rule_id="MATOMO-003",
                severity="HIGH",
                key="General.trusted_hosts[]",
                message="No trusted_hosts[] entries configured under [General].",
                remediation='Specify explicit production hostnames, e.g., trusted_hosts[] = "analytics.example.org".',
                line=0,
            )
        )
    else:
        for host_val, h_ln in trusted_hosts:
            host_clean = host_val.strip().lower().split(":", 1)[0]
            if "*" in host_clean or host_clean in {"0.0.0.0", "localhost"}:
                findings.append(
                    Finding(
                        rule_id="MATOMO-003",
                        severity="HIGH",
                        key="General.trusted_hosts[]",
                        message=f"trusted_hosts[] contains wildcard or non-production host '{host_val}'.",
                        remediation="Replace wildcards/localhost with exact production FQDNs.",
                        line=h_ln,
                    )
                )

    # 3. General.salt entropy
    salt, ln_salt = get_one("General", "salt")
    if not salt or len(salt) < 32 or shannon_entropy(salt) < 3.2:
        findings.append(
            Finding(
                rule_id="MATOMO-004",
                severity="CRITICAL",
                key="General.salt",
                message="General.salt is missing, shorter than 32 characters, or has low entropy.",
                remediation="Set a cryptographically random 32+ character hex salt under [General].",
                line=ln_salt,
            )
        )

    # 4. CORS wildcard
    for cors_val, c_ln in get_list("General", "cors_domains[]"):
        if cors_val.strip() == "*":
            findings.append(
                Finding(
                    rule_id="MATOMO-005",
                    severity="HIGH",
                    key="General.cors_domains[]",
                    message="cors_domains[] includes wildcard '*', allowing any origin to query Matomo APIs.",
                    remediation="Restrict cors_domains[] to trusted origins.",
                    line=c_ln,
                )
            )

    # 5. Database credentials & TLS
    db_host, ln_dbh = get_one("database", "host")
    db_user, ln_dbu = get_one("database", "username")
    db_pass, ln_dbp = get_one("database", "password")
    db_ssl, _ = get_one("database", "enable_ssl")
    if not db_pass or db_pass.lower() in WEAK_PASSWORDS or len(db_pass) < 14:
        findings.append(
            Finding(
                rule_id="MATOMO-006",
                severity="CRITICAL",
                key="database.password",
                message="database.password is missing, weak, or shorter than 14 characters.",
                remediation="Use a random >=16-character database password.",
                line=ln_dbp,
            )
        )
    if db_user.lower() in {"root", "admin"}:
        findings.append(
            Finding(
                rule_id="MATOMO-007",
                severity="MEDIUM",
                key="database.username",
                message=f"database.username uses privileged account '{db_user}'.",
                remediation="Create a dedicated least-privilege MySQL/MariaDB user for Matomo.",
                line=ln_dbu,
            )
        )
    if is_remote_host(db_host) and db_ssl.lower() not in TRUTHY:
        findings.append(
            Finding(
                rule_id="MATOMO-008",
                severity="HIGH",
                key="database.enable_ssl",
                message=f"Remote database host '{db_host}' does not enable TLS (database.enable_ssl != 1).",
                remediation="Set enable_ssl = 1 and configure ssl_ca under [database].",
                line=ln_dbh,
            )
        )

    # 6. Debug / screen logging
    dbg_on, ln_dbg = get_one("Debug", "enabled")
    if dbg_on.lower() in TRUTHY:
        findings.append(
            Finding(
                rule_id="MATOMO-009",
                severity="HIGH",
                key="Debug.enabled",
                message="Debug.enabled = 1 exposes verbose diagnostic internals in production.",
                remediation="Disable [Debug] enabled = 0 in production.",
                line=ln_dbg,
            )
        )
    log_level, ln_ll = get_one("log", "log_level")
    writer_items = get_list("log", "log_writers[]")
    screen_lns = [ln_w for w, ln_w in writer_items if w.lower() == "screen"]
    if screen_lns:
        findings.append(
            Finding(
                rule_id="MATOMO-010",
                severity="HIGH",
                key="log.log_writers[]",
                message="log_writers[] includes 'screen', leaking server stack traces/logs into HTTP responses.",
                remediation='Remove "screen" from log_writers[] and log only to "file" or "syslog".',
                line=screen_lns[0],
            )
        )
    if log_level.upper() == "DEBUG":
        findings.append(
            Finding(
                rule_id="MATOMO-011",
                severity="LOW",
                key="log.log_level",
                message="log_level = DEBUG increases log volume and risk of PII/token exposure.",
                remediation="Set log_level = WARN or ERROR in production.",
                line=ln_ll,
            )
        )

    return findings


def compute_score(findings: List[Finding]) -> int:
    weights = {"CRITICAL": 30, "HIGH": 18, "MEDIUM": 10, "LOW": 4}
    return max(0, 100 - sum(weights.get(f.severity, 5) for f in findings))


def run_self_test() -> int:
    secure_ini = """
    ; <?php exit; ?> DO NOT REMOVE THIS LINE
    [database]
    host = "db.example.org"
    username = "matomo_app"
    password = "M9#vR2!kL8@qW4$xN7^pT5"
    dbname = "matomo"
    enable_ssl = 1

    [General]
    force_ssl = 1
    salt = "a7f3c9e1d5b804269e1c3a5f7d9b2e48"
    trusted_hosts[] = "analytics.example.org"
    cors_domains[] = "https://portal.example.org"

    [Debug]
    enabled = 0

    [log]
    log_writers[] = "file"
    log_level = WARN
    """
    f_sec = audit_ini(parse_matomo_ini(secure_ini))
    assert len(f_sec) == 0, f"Expected 0 findings on hardened config, got {f_sec}"

    vuln_ini = """
    ; <?php exit; ?> DO NOT REMOVE THIS LINE
    [database]
    host = "10.0.5.20"
    username = "root"
    password = "matomo" ; weak

    [General]
    force_ssl = 0
    enable_trusted_host_check = 0
    salt = "short"
    trusted_hosts[] = "*.example.org"
    cors_domains[] = "*"

    [Debug]
    enabled = 1

    [log]
    log_writers[] = "screen"
    log_level = DEBUG
    """
    f_vuln = audit_ini(parse_matomo_ini(vuln_ini))
    ids = {f.rule_id for f in f_vuln}
    expected = {f"MATOMO-{i:03d}" for i in range(1, 12)}
    assert expected.issubset(ids), f"Missing expected findings: {expected - ids}"

    print(
        f"SELF-TEST PASS: secure=0 findings (score=100), vulnerable={len(f_vuln)} findings (score={compute_score(f_vuln)})"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Matomo config.ini.php for security misconfigurations.")
    parser.add_argument("ini_file", nargs="?", help="Path to Matomo config.ini.php")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.ini_file:
        parser.error("Provide an ini_file path or use --self-test.")

    text = Path(args.ini_file).read_text(encoding="utf-8")
    findings = audit_ini(parse_matomo_ini(text))
    score = compute_score(findings)
    if args.json:
        print(json.dumps({"score": score, "findings": [asdict(f) for f in findings]}, indent=2, ensure_ascii=False))
    else:
        print(f"Matomo Security Audit Score: {score}/100 ({len(findings)} findings)")
        for f in findings:
            loc = f" (line {f.line})" if f.line else ""
            print(f"[{f.severity}] {f.rule_id} {f.key}{loc}: {f.message}\n  -> Fix: {f.remediation}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
