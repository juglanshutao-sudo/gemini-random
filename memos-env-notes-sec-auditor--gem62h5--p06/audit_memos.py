#!/usr/bin/env python3
"""Memos (.env) Self-Hosted Note-Taking Security Auditor.

Audits Memos environment configurations for development mode exposure,
plaintext HTTP instance URLs, wildcard bind addresses, weak database DSN
credentials, missing remote DB TLS, and public/unauthenticated risks.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.parse import parse_qs, urlparse

WEAK_PASSWORDS = {
    "",
    "memos",
    "password",
    "changeme",
    "secret",
    "admin",
    "root",
    "postgres",
    "123456",
    "12345678",
    "test",
    "default",
}
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "db", "postgres", "mysql", "mariadb"}
TRUTHY = {"1", "true", "yes", "on"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str
    line: int = 0


def parse_env_value(raw: str) -> str:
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
                nxt = raw[i + 1]
                out.append({"n": "\n", "r": "\r", "t": "\t", '"': '"', "\\": "\\"}.get(nxt, nxt))
                i += 2
                continue
            if ch == quote:
                break
            out.append(ch)
            i += 1
        return "".join(out)
    m = re.search(r"\s+#", raw)
    if m:
        raw = raw[: m.start()]
    return raw.strip()


def parse_env_text(text: str) -> Dict[str, Tuple[str, int]]:
    env: Dict[str, Tuple[str, int]] = {}
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", k):
            continue
        env[k] = (parse_env_value(v), lineno)
    return env


def is_remote_host(host: str) -> bool:
    h = (host or "").strip().lower().strip("[]")
    if not h or h in LOCAL_HOSTS or h.startswith("127.") or h.endswith(".local"):
        return False
    return True


def safe_urlparse(url: str):
    try:
        p = urlparse(url)
        _ = p.port
        return p
    except ValueError:
        return None


def parse_go_mysql_dsn(dsn: str):
    """Parse Go go-sql-driver/mysql DSN: user:pass@tcp(host:port)/db?params."""
    m = re.match(r"^(?:(?P<user>[^:@/]*)(?::(?P<pw>[^@/]*))?@)?(?:tcp\((?P<host>[^)]+)\))?/(?P<db>[^?]*)(?:\?(?P<qs>.*))?$", dsn)
    if not m or not m.group("host"):
        return None
    host_port = m.group("host").strip()
    if host_port.startswith("["):
        host = host_port.split("]", 1)[0].lstrip("[")
    elif ":" in host_port:
        host = host_port.rsplit(":", 1)[0]
    else:
        host = host_port
    return {
        "username": m.group("user") or "",
        "password": m.group("pw") or "",
        "hostname": host,
        "query": m.group("qs") or "",
    }


def audit_env(env: Dict[str, Tuple[str, int]]) -> List[Finding]:
    findings: List[Finding] = []

    def get(k: str) -> Tuple[str, int]:
        return env.get(k, ("", 0))

    # 1. MEMOS_MODE
    mode, ln = get("MEMOS_MODE")
    if mode.lower() in {"dev", "demo", "development"}:
        findings.append(
            Finding(
                rule_id="MEMOS-001",
                severity="CRITICAL",
                key="MEMOS_MODE",
                message=f"MEMOS_MODE='{mode}' runs Memos in non-production mode (demo/dev data & relaxed guards).",
                remediation="Set MEMOS_MODE=prod for all production deployments.",
                line=ln,
            )
        )

    # 2. MEMOS_ADDR exposure
    addr, ln = get("MEMOS_ADDR")
    if addr.strip() in {"0.0.0.0", "::", "*"}:
        findings.append(
            Finding(
                rule_id="MEMOS-002",
                severity="MEDIUM",
                key="MEMOS_ADDR",
                message=f"MEMOS_ADDR='{addr}' binds Memos to all network interfaces.",
                remediation="Bind to 127.0.0.1 behind a TLS reverse proxy unless running in an isolated container network.",
                line=ln,
            )
        )

    # 3. MEMOS_INSTANCE_URL HTTPS check
    inst_url, ln = get("MEMOS_INSTANCE_URL")
    if inst_url:
        parsed = safe_urlparse(inst_url)
        if parsed is None or not parsed.scheme or not parsed.hostname:
            findings.append(
                Finding(
                    rule_id="MEMOS-003",
                    severity="MEDIUM",
                    key="MEMOS_INSTANCE_URL",
                    message=f"MEMOS_INSTANCE_URL ('{inst_url}') is malformed.",
                    remediation="Set MEMOS_INSTANCE_URL to a valid https:// FQDN.",
                    line=ln,
                )
            )
        elif parsed.scheme.lower() == "http" and is_remote_host(parsed.hostname or ""):
            findings.append(
                Finding(
                    rule_id="MEMOS-003",
                    severity="HIGH",
                    key="MEMOS_INSTANCE_URL",
                    message=f"MEMOS_INSTANCE_URL ('{inst_url}') uses plaintext HTTP on a non-localhost host.",
                    remediation="Use https:// for MEMOS_INSTANCE_URL to protect session cookies and OAuth callbacks.",
                    line=ln,
                )
            )

    # 4. MEMOS_DRIVER + MEMOS_DSN audit
    driver, _ = get("MEMOS_DRIVER")
    dsn, ln_dsn = get("MEMOS_DSN")
    if driver.lower() in {"postgres", "postgresql", "mysql"}:
        if not dsn:
            findings.append(
                Finding(
                    rule_id="MEMOS-004",
                    severity="HIGH",
                    key="MEMOS_DSN",
                    message=f"MEMOS_DRIVER='{driver}' is set without MEMOS_DSN.",
                    remediation="Provide a valid encrypted MEMOS_DSN via secret management.",
                    line=ln_dsn,
                )
            )
        else:
            go_dsn = parse_go_mysql_dsn(dsn) if (driver.lower() == "mysql" and "://" not in dsn and "@tcp(" in dsn) else None
            parsed = None if go_dsn is not None else safe_urlparse(dsn if "://" in dsn else f"{driver}://{dsn}")
            if go_dsn is None and parsed is None:
                findings.append(
                    Finding(
                        rule_id="MEMOS-004",
                        severity="MEDIUM",
                        key="MEMOS_DSN",
                        message="MEMOS_DSN could not be parsed as a valid URI.",
                        remediation="Verify DSN syntax and URL-encode special password characters.",
                        line=ln_dsn,
                    )
                )
            else:
                if go_dsn is not None:
                    pw = go_dsn["password"]
                    user = go_dsn["username"].lower()
                    host = go_dsn["hostname"]
                    qs = {k.lower(): [x.lower() for x in v] for k, v in parse_qs(go_dsn["query"]).items()}
                else:
                    pw = parsed.password or ""
                    user = (parsed.username or "").lower()
                    host = parsed.hostname or ""
                    qs = {k.lower(): [x.lower() for x in v] for k, v in parse_qs(parsed.query).items()}

                if pw.lower() in WEAK_PASSWORDS or len(pw) < 14:
                    findings.append(
                        Finding(
                            rule_id="MEMOS-005",
                            severity="CRITICAL",
                            key="MEMOS_DSN",
                            message="Database password in MEMOS_DSN is missing, weak, or shorter than 14 characters.",
                            remediation="Rotate the database password to a random >=16-character secret.",
                            line=ln_dsn,
                        )
                    )
                if user in {"root", "postgres", "admin"}:
                    findings.append(
                        Finding(
                            rule_id="MEMOS-006",
                            severity="MEDIUM",
                            key="MEMOS_DSN",
                            message=f"MEMOS_DSN connects as privileged DB user '{user}'.",
                            remediation="Use a dedicated least-privilege database user for Memos.",
                            line=ln_dsn,
                        )
                    )
                if is_remote_host(host):
                    if driver.lower() in {"postgres", "postgresql"}:
                        sslmode = (qs.get("sslmode") or [""])[0]
                        if sslmode not in {"require", "verify-ca", "verify-full"}:
                            findings.append(
                                Finding(
                                    rule_id="MEMOS-007",
                                    severity="HIGH",
                                    key="MEMOS_DSN",
                                    message=f"Remote PostgreSQL host '{host}' lacks strict sslmode (got '{sslmode or '<unset>'}').",
                                    remediation="Append ?sslmode=require (or verify-full) to MEMOS_DSN.",
                                    line=ln_dsn,
                                )
                            )
                    elif driver.lower() == "mysql":
                        tls = (qs.get("tls") or [""])[0]
                        if tls not in {"true", "custom"}:
                            findings.append(
                                Finding(
                                    rule_id="MEMOS-007",
                                    severity="HIGH",
                                    key="MEMOS_DSN",
                                    message=f"Remote MySQL host '{host}' lacks TLS parameter (tls=true).",
                                    remediation="Append tls=true to MEMOS_DSN.",
                                    line=ln_dsn,
                                )
                            )

    # 5. MEMOS_PUBLIC / open access
    pub, ln = get("MEMOS_PUBLIC")
    if pub.lower() in TRUTHY:
        findings.append(
            Finding(
                rule_id="MEMOS-008",
                severity="MEDIUM",
                key="MEMOS_PUBLIC",
                message="MEMOS_PUBLIC=true exposes public notes and explore feeds to unauthenticated visitors.",
                remediation="Set MEMOS_PUBLIC=false for private personal/team knowledge bases.",
                line=ln,
            )
        )

    # 6. MEMOS_DATA in /tmp
    data_dir, ln = get("MEMOS_DATA")
    if data_dir == "/tmp" or data_dir.startswith("/tmp/"):
        findings.append(
            Finding(
                rule_id="MEMOS-009",
                severity="HIGH",
                key="MEMOS_DATA",
                message=f"MEMOS_DATA='{data_dir}' stores SQLite/attachments in ephemeral /tmp.",
                remediation="Mount a persistent, restricted-permission volume (e.g., /var/opt/memos).",
                line=ln,
            )
        )

    # 7. Debug / Metric exposure
    metric, ln = get("MEMOS_METRIC")
    if metric.lower() in TRUTHY and addr.strip() in {"0.0.0.0", "::", "*"}:
        findings.append(
            Finding(
                rule_id="MEMOS-010",
                severity="LOW",
                key="MEMOS_METRIC",
                message="MEMOS_METRIC=true with wildcard bind may expose internal telemetry.",
                remediation="Disable MEMOS_METRIC or restrict metrics endpoints at the reverse proxy.",
                line=ln,
            )
        )

    return findings


def compute_score(findings: List[Finding]) -> int:
    weights = {"CRITICAL": 30, "HIGH": 18, "MEDIUM": 10, "LOW": 4}
    return max(0, 100 - sum(weights.get(f.severity, 5) for f in findings))


def run_self_test() -> int:
    secure_cfg = """
    MEMOS_MODE=prod
    MEMOS_ADDR=127.0.0.1
    MEMOS_PORT=5230
    MEMOS_DATA=/var/opt/memos
    MEMOS_INSTANCE_URL="https://notes.example.org"
    MEMOS_DRIVER=postgres
    MEMOS_DSN="postgres://memos_app:T8%23kQ2%21vR9%40mL4%24pW6@db.example.org:5432/memos?sslmode=verify-full"
    MEMOS_PUBLIC=false
    """
    f_sec = audit_env(parse_env_text(secure_cfg))
    assert len(f_sec) == 0, f"Expected 0 findings on hardened config, got {f_sec}"

    vuln_cfg = """
    export MEMOS_MODE=demo # bad
    MEMOS_ADDR=0.0.0.0
    MEMOS_DATA=/tmp/memos_data
    MEMOS_INSTANCE_URL=http://notes.example.org
    MEMOS_DRIVER=postgres
    MEMOS_DSN="postgres://postgres:memos@10.0.1.50:5432/memos?sslmode=disable"
    MEMOS_PUBLIC=true
    MEMOS_METRIC=true
    """
    f_vuln = audit_env(parse_env_text(vuln_cfg))
    ids = {f.rule_id for f in f_vuln}
    expected = {
        "MEMOS-001",
        "MEMOS-002",
        "MEMOS-003",
        "MEMOS-005",
        "MEMOS-006",
        "MEMOS-007",
        "MEMOS-008",
        "MEMOS-009",
        "MEMOS-010",
    }
    assert expected.issubset(ids), f"Missing expected findings: {expected - ids}"

    bad_url = 'MEMOS_MODE=prod\nMEMOS_INSTANCE_URL="http://[::1:5230"\n'
    f_bad = audit_env(parse_env_text(bad_url))
    assert any(f.rule_id == "MEMOS-003" for f in f_bad), "Expected MEMOS-003 on malformed URL"

    print(
        f"SELF-TEST PASS: secure=0 findings (score=100), vulnerable={len(f_vuln)} findings (score={compute_score(f_vuln)}), malformed_url=handled"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Memos .env configuration for security misconfigurations.")
    parser.add_argument("env_file", nargs="?", help="Path to Memos .env file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.env_file:
        parser.error("Provide an env_file path or use --self-test.")

    text = Path(args.env_file).read_text(encoding="utf-8")
    findings = audit_env(parse_env_text(text))
    score = compute_score(findings)
    if args.json:
        print(json.dumps({"score": score, "findings": [asdict(f) for f in findings]}, indent=2, ensure_ascii=False))
    else:
        print(f"Memos Security Audit Score: {score}/100 ({len(findings)} findings)")
        for f in findings:
            loc = f" (line {f.line})" if f.line else ""
            print(f"[{f.severity}] {f.rule_id} {f.key}{loc}: {f.message}\n  -> Fix: {f.remediation}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
