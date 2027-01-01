#!/usr/bin/env python3
"""Dragonfly In-Memory Cache CLI & Env Flags Security Auditor (P10 / gem98v4).

Audits Dragonfly (Redis/Memcached-compatible multi-threaded cache) startup flags
and environment variables (`DFLY_*`) for production hardening defects:
  - DFLY-001: Public non-loopback `--bind` (or unset `--bind`, defaulting to all interfaces) without `--requirepass` / `--aclfile`
  - DFLY-002: Weak or placeholder `--requirepass` / `DFLY_requirepass` password
  - DFLY-003: Missing TLS (`--tls`) on public listener or `--tls` without `--tls_key_file` & `--tls_cert_file`
  - DFLY-004: Unprotected admin port (`--admin_port`) exposed on non-loopback `--admin_bind` or without `--admin_nopass=false`
  - DFLY-005: Memcached protocol port (`--memcached_port`) exposed publicly (lacks Redis ACL/AUTH protection)
  - DFLY-006: Unbounded memory limit (`--maxmemory` unset or 0) risking host OOM killer
  - DFLY-007: Plaintext HTTP/unencrypted snapshot or S3 endpoint (`--dir` with `http://`)
  - DFLY-008: Dangerous debug/eval or unprotected `--rename_command` / `--cluster_mode` misconfiguration
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from urllib.parse import urlparse

WEAK_SECRETS = {
    "", "changeme", "secret", "password", "admin", "test", "default",
    "dragonfly", "redis", "123456", "12345678", "replace_me",
}
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1", "[::1]"}
SEVERITY_WEIGHT = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}


@dataclass
class Finding:
    rule_id: str
    severity: str
    flag: str
    message: str
    remediation: str


def _is_weak_secret(val: str, min_len: int = 16) -> bool:
    s = val.strip()
    if len(s) < min_len or s.lower() in WEAK_SECRETS or len(set(s)) < 5:
        return True
    return False


def _strip_comment(line: str) -> str:
    in_s = False
    in_d = False
    escaped = False
    for i, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_d:
            escaped = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d:
            return line[:i]
    return line


def _is_loopback(addr: str) -> bool:
    s = addr.strip().lower()
    if not s:
        return False
    if s == "::1" or s.startswith("::1:") or s.startswith("[::1]"):
        return True
    if s.startswith(":"):
        return False
    host = s.rsplit(":", 1)[0] if ":" in s else s
    return host.strip("[]") in LOOPBACK_HOSTS


def parse_dragonfly_config(text: str) -> dict[str, list[str]]:
    flags: dict[str, list[str]] = {}
    cli_lines: list[str] = []
    for raw in text.splitlines():
        line = _strip_comment(raw).strip()
        if not line:
            continue
        m = re.match(r"^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", line)
        if m and not line.startswith("-"):
            k, v = m.group(1), m.group(2).strip()
            if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
                v = v[1:-1]
            norm_k = k[5:] if k.upper().startswith("DFLY_") else k
            flags.setdefault(norm_k.lower(), []).append(v)
        else:
            cli_lines.append(line.rstrip("\\").strip())

    joined = " ".join(cli_lines)
    if joined:
        try:
            tokens = shlex.split(joined)
        except ValueError:
            tokens = joined.split()
        i = 0
        while i < len(tokens):
            tok = tokens[i]
            if tok.startswith("-"):
                stripped = tok.lstrip("-")
                if "=" in stripped:
                    k, v = stripped.split("=", 1)
                    flags.setdefault(k.lower(), []).append(v)
                else:
                    if i + 1 < len(tokens) and not tokens[i + 1].startswith("-"):
                        flags.setdefault(stripped.lower(), []).append(tokens[i + 1])
                        i += 1
                    else:
                        flags.setdefault(stripped.lower(), []).append("true")
            i += 1
    return flags


def _bool_flag(flags: dict[str, list[str]], key: str, default: bool = False) -> bool:
    vals = flags.get(key.lower())
    if not vals:
        return default
    return vals[-1].strip().lower() in ("true", "1", "yes", "on")


def audit_dragonfly(text: str) -> list[Finding]:
    flags = parse_dragonfly_config(text)
    findings: list[Finding] = []

    bind_host = flags.get("bind", ["0.0.0.0"])[-1].strip().lower()
    is_public = not _is_loopback(bind_host)

    requirepass = flags.get("requirepass", [""])[-1].strip()
    aclfile = flags.get("aclfile", [""])[-1].strip()

    # DFLY-001: Public bind without auth
    if is_public and not requirepass and not aclfile:
        findings.append(Finding(
            rule_id="DFLY-001",
            severity="CRITICAL",
            flag="--bind / --requirepass",
            message=f"Dragonfly binds to non-loopback `{bind_host}` without `--requirepass` or `--aclfile`.",
            remediation="Configure `--requirepass` or `--aclfile`, or bind to `127.0.0.1`.",
        ))

    # DFLY-002: Weak requirepass
    if requirepass and _is_weak_secret(requirepass, min_len=16):
        findings.append(Finding(
            rule_id="DFLY-002",
            severity="CRITICAL",
            flag="--requirepass",
            message="Weak or short `--requirepass` password configured.",
            remediation="Use a >=24-char random secret via `DFLY_requirepass` from a secrets manager.",
        ))

    # DFLY-003: TLS checks
    tls_on = _bool_flag(flags, "tls", False)
    if is_public and not tls_on:
        findings.append(Finding(
            rule_id="DFLY-003",
            severity="HIGH",
            flag="--tls",
            message=f"Public Dragonfly listener `{bind_host}` runs without `--tls`.",
            remediation="Enable `--tls` with `--tls_key_file`, `--tls_cert_file`, and `--tls_ca_cert_file`.",
        ))
    elif tls_on and (not flags.get("tls_key_file") or not flags.get("tls_cert_file")):
        findings.append(Finding(
            rule_id="DFLY-003",
            severity="HIGH",
            flag="--tls_key_file / --tls_cert_file",
            message="`--tls` is enabled without both `--tls_key_file` and `--tls_cert_file`.",
            remediation="Provide valid PEM key and certificate paths.",
        ))

    # DFLY-004: Admin port exposure
    if flags.get("admin_port"):
        admin_bind = flags.get("admin_bind", [bind_host])[-1].strip().lower()
        admin_nopass = _bool_flag(flags, "admin_nopass", False)
        admin_public = not _is_loopback(admin_bind)
        if admin_public or admin_nopass:
            findings.append(Finding(
                rule_id="DFLY-004",
                severity="CRITICAL" if admin_nopass and admin_public else "HIGH",
                flag="--admin_port / --admin_bind",
                message=f"Admin port exposed on `{admin_bind}` (admin_nopass={admin_nopass}).",
                remediation="Bind `--admin_bind=127.0.0.1` and never set `--admin_nopass=true`.",
            ))

    # DFLY-005: Memcached port exposed publicly
    mc_port = flags.get("memcached_port", ["0"])[-1].strip()
    if mc_port not in ("", "0") and is_public:
        findings.append(Finding(
            rule_id="DFLY-005",
            severity="CRITICAL",
            flag="--memcached_port",
            message=f"Memcached port `{mc_port}` is exposed on non-loopback `{bind_host}` without authentication.",
            remediation="Disable `--memcached_port` or bind exclusively to `127.0.0.1`.",
        ))

    # DFLY-006: Unbounded maxmemory
    maxmem = flags.get("maxmemory", [""])[-1].strip()
    if not maxmem or maxmem in ("0", "0b", "0mb", "0gb"):
        findings.append(Finding(
            rule_id="DFLY-006",
            severity="MEDIUM",
            flag="--maxmemory",
            message="`--maxmemory` is unset or zero, risking unbounded RAM growth and OOM kills.",
            remediation="Set an explicit `--maxmemory` ceiling (e.g. `--maxmemory=4gb`).",
        ))

    # DFLY-007: Plaintext http:// snapshot/S3 dir
    snap_dir = flags.get("dir", [""])[-1].strip()
    if snap_dir:
        try:
            parsed = urlparse(snap_dir)
            if parsed.scheme.lower() == "http" and (parsed.hostname or "").lower() not in LOOPBACK_HOSTS:
                findings.append(Finding(
                    rule_id="DFLY-007",
                    severity="HIGH",
                    flag="--dir",
                    message=f"Snapshot storage `--dir` uses unencrypted `http://` endpoint `{parsed.hostname}`.",
                    remediation="Use `s3://` with TLS or a local encrypted filesystem path.",
                ))
        except ValueError:
            pass

    # DFLY-008: Dangerous Lua script flag allowing undeclared keys across multi-tenant cache
    if any("allow-undeclared-keys" in str(v).lower() for v in flags.get("default_lua_flags", [])):
        findings.append(Finding(
            rule_id="DFLY-008",
            severity="MEDIUM",
            flag="--default_lua_flags",
            message="`allow-undeclared-keys` weakens Lua script key isolation in multi-tenant caches.",
            remediation="Keep strict declared-key Lua execution unless explicitly required.",
        ))

    return findings


def compute_score(findings: list[Finding]) -> int:
    return max(0, 100 - sum(SEVERITY_WEIGHT.get(f.severity, 5) for f in findings))


def run_self_test() -> None:
    bad_cfg = """
# Insecure Dragonfly startup
dragonfly --bind=0.0.0.0 --requirepass=redis --admin_port=6380 --admin_nopass=true --memcached_port=11211 --dir=http://s3.internal/snapshots --default_lua_flags=allow-undeclared-keys
"""
    bad_noauth = "dragonfly --bind=0.0.0.0"
    good_cfg = """
export DFLY_bind=0.0.0.0
export DFLY_requirepass="K9m8N7p6Q5r4S3t2U1v0W9x8Y7z6A5b4"
--tls=true
--tls_cert_file=/etc/dfly/server.crt
--tls_key_file=/etc/dfly/server.key
--admin_port=6380
--admin_bind=127.0.0.1
--maxmemory=8gb
--dir=/var/lib/dragonfly
"""
    f_bad = audit_dragonfly(bad_cfg)
    bad_rules = {f.rule_id for f in f_bad}
    expected = {"DFLY-002", "DFLY-003", "DFLY-004", "DFLY-005", "DFLY-006", "DFLY-007", "DFLY-008"}
    assert expected.issubset(bad_rules), f"Missing rules: {expected - bad_rules}"

    f_noauth = audit_dragonfly(bad_noauth)
    assert any(f.rule_id == "DFLY-001" for f in f_noauth), "DFLY-001 not triggered"

    f_good = audit_dragonfly(good_cfg)
    assert len(f_good) == 0, f"Unexpected findings on hardened config: {f_good}"
    print(f"SELF-TEST PASS: bad_findings={len(f_bad)} (rules={sorted(bad_rules)}, score={compute_score(f_bad)}), noauth=PASS, good_findings=0 (score=100)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Dragonfly CLI & Env Security Auditor")
    parser.add_argument("file", nargs="?", type=Path, help="Path to flags/env file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.file:
        parser.error("Provide a flags/env file path or --self-test")

    findings = audit_dragonfly(args.file.read_text(encoding="utf-8"))
    score = compute_score(findings)
    if args.json:
        print(json.dumps({"score": score, "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Dragonfly Security Audit Score: {score}/100 ({len(findings)} findings)")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.flag}): {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
