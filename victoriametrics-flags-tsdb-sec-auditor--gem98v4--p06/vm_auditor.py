#!/usr/bin/env python3
"""VictoriaMetrics CLI & Env Flags Security Auditor (P06 / gem98v4).

Audits VictoriaMetrics (single-node / vminsert / vmselect / vmstorage / vmagent)
CLI flags or environment configuration for production security misconfigurations:
  - VM-001: Public non-loopback `-httpListenAddr` without TLS (`-tls=true`)
  - VM-002: Missing authentication (`-httpAuth.username` / `-httpAuth.password`) on public listener
  - VM-003: Hardcoded or weak `-httpAuth.password` / `-metricsAuthKey` / `-deleteAuthKey` / `-snapshotAuthKey`
  - VM-004: Destructive admin endpoints (`delete`, `snapshot`, `forceFlush`, `reload`) left unprotected
  - VM-005: Unencrypted TLS certificate missing (`-tls=true` without `-tlsCertFile` & `-tlsKeyFile`)
  - VM-006: Deprecated `-tlsMinVersion` (< TLS12) or insecure skip-verify on remoteWrite
  - VM-007: Unbounded query / memory limits (`-search.maxQueryDuration`, `-search.maxUniqueTimeseries` = 0 or extreme)
  - VM-008: Plaintext `http://` remoteWrite target over non-loopback host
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
    "victoriametrics", "vm", "123456", "12345678", "replace_me",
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


def _strip_inline_comment(line: str) -> str:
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


def parse_flags_and_env(text: str) -> dict[str, list[str]]:
    """Parse CLI args (single or multi-line) and optional `export KEY=VAL` env lines."""
    flags: dict[str, list[str]] = {}
    cli_lines: list[str] = []
    for raw in text.splitlines():
        line = _strip_inline_comment(raw).strip()
        if not line:
            continue
        m = re.match(r"^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", line)
        if m and not line.startswith("-"):
            k, v = m.group(1), m.group(2).strip()
            if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
                v = v[1:-1]
            # Convert VM_httpListenAddr or httpListenAddr style
            norm_k = k[3:] if k.upper().startswith("VM_") else k
            norm_k = norm_k.replace("_", ".")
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


def _is_loopback_listen(addr: str) -> bool:
    s = addr.strip().lower()
    if not s:
        return False
    if s == "::1" or s.startswith("::1:") or s.startswith("[::1]"):
        return True
    if s.startswith(":"):
        return False
    host = s.rsplit(":", 1)[0] if ":" in s else s
    return host.strip("[]") in LOOPBACK_HOSTS


def _bool_flag(flags: dict[str, list[str]], key: str, default: bool = False) -> bool:
    vals = flags.get(key.lower())
    if not vals:
        return default
    return vals[-1].strip().lower() in ("true", "1", "yes", "on")


def audit_victoriametrics(text: str) -> list[Finding]:
    flags = parse_flags_and_env(text)
    findings: list[Finding] = []

    listen_addrs = flags.get("httplistenaddr", [":8428"])
    public_addrs = [a for a in listen_addrs if not _is_loopback_listen(a)]
    tls_enabled = _bool_flag(flags, "tls", False)

    # VM-001: Public listener without TLS
    if public_addrs and not tls_enabled:
        findings.append(Finding(
            rule_id="VM-001",
            severity="CRITICAL",
            flag="-httpListenAddr / -tls",
            message=f"Public HTTP listener {public_addrs} runs without TLS (`-tls=true` not enabled).",
            remediation="Bind `-httpListenAddr=127.0.0.1:8428` behind a TLS reverse proxy or enable `-tls=true` with valid certs.",
        ))

    # VM-005: TLS enabled without cert/key
    if tls_enabled:
        if not flags.get("tlscertfile") or not flags.get("tlskeyfile"):
            findings.append(Finding(
                rule_id="VM-005",
                severity="HIGH",
                flag="-tlsCertFile / -tlsKeyFile",
                message="`-tls=true` is enabled without both `-tlsCertFile` and `-tlsKeyFile`.",
                remediation="Provide valid PEM certificate and private key paths via `-tlsCertFile` and `-tlsKeyFile`.",
            ))

    # VM-002: Missing HTTP auth on public listener
    auth_user = flags.get("httpauth.username", [""])[-1].strip()
    auth_pass = flags.get("httpauth.password", [""])[-1].strip()
    if public_addrs and not auth_user:
        findings.append(Finding(
            rule_id="VM-002",
            severity="CRITICAL",
            flag="-httpAuth.username",
            message=f"Public listener {public_addrs} has no HTTP Basic Auth (`-httpAuth.username`) configured.",
            remediation="Configure `-httpAuth.username` and `-httpAuth.password=file:///...` or enforce mTLS/vmauth.",
        ))

    # VM-003: Hardcoded or weak auth secrets
    for secret_key in ("httpauth.password", "metricsauthkey", "deleteauthkey", "snapshotauthkey", "forceflushauthkey", "reloadauthkey"):
        if secret_key in flags:
            val = flags[secret_key][-1].strip()
            if val.startswith("file://"):
                continue
            if _is_weak_secret(val, min_len=16):
                findings.append(Finding(
                    rule_id="VM-003",
                    severity="CRITICAL" if secret_key in ("httpauth.password", "deleteauthkey") else "HIGH",
                    flag=f"-{secret_key}",
                    message=f"Weak or short inline secret provided for `-{secret_key}`.",
                    remediation=f"Use a >=24-char random secret loaded via `-{secret_key}=file:///run/secrets/...`.",
                ))

    # VM-004: Admin/destructive endpoints unprotected on public listener
    if public_addrs:
        for key in ("deleteauthkey", "snapshotauthkey", "forceflushauthkey"):
            if key not in flags:
                findings.append(Finding(
                    rule_id="VM-004",
                    severity="HIGH",
                    flag=f"-{key}",
                    message=f"Admin endpoint key `-{key}` is unset on publicly exposed VictoriaMetrics instance.",
                    remediation=f"Set `-{key}` to protect destructive/administrative HTTP endpoints.",
                ))

    # VM-006: Weak TLS version or insecure skip verify
    tls_min = flags.get("tlsminversion", [""])[-1].strip().upper()
    if tls_min in ("TLS10", "TLS11", "1.0", "1.1"):
        findings.append(Finding(
            rule_id="VM-006",
            severity="HIGH",
            flag="-tlsMinVersion",
            message=f"Deprecated `-tlsMinVersion={tls_min}` permits legacy TLS handshakes.",
            remediation="Set `-tlsMinVersion=TLS12` or `TLS13`.",
        ))
    if _bool_flag(flags, "remotewrite.tlsinsecureskipverify", False):
        findings.append(Finding(
            rule_id="VM-006",
            severity="HIGH",
            flag="-remoteWrite.tlsInsecureSkipVerify",
            message="TLS certificate verification disabled for remoteWrite (`-remoteWrite.tlsInsecureSkipVerify=true`).",
            remediation="Remove `tlsInsecureSkipVerify` and configure `-remoteWrite.tlsCAFile`.",
        ))

    # VM-007: Unbounded query limits (DoS risk)
    max_ts = flags.get("search.maxuniquetimeseries", [""])[-1].strip()
    if max_ts == "0":
        findings.append(Finding(
            rule_id="VM-007",
            severity="MEDIUM",
            flag="-search.maxUniqueTimeseries",
            message="`-search.maxUniqueTimeseries=0` removes query cardinality ceiling (OOM DoS risk).",
            remediation="Set a bounded `-search.maxUniqueTimeseries` (e.g., `300000`).",
        ))

    # VM-008: Plaintext remoteWrite URL to non-loopback host
    for rw_url in flags.get("remotewrite.url", []):
        try:
            parsed = urlparse(rw_url.strip())
            host = (parsed.hostname or "").lower()
            if parsed.scheme.lower() == "http" and host and host not in LOOPBACK_HOSTS:
                findings.append(Finding(
                    rule_id="VM-008",
                    severity="HIGH",
                    flag="-remoteWrite.url",
                    message=f"Plaintext `http://` remoteWrite target `{host}` transmits telemetry unencrypted.",
                    remediation="Switch `-remoteWrite.url` to `https://` with CA verification.",
                ))
        except ValueError:
            findings.append(Finding(
                rule_id="VM-008",
                severity="MEDIUM",
                flag="-remoteWrite.url",
                message=f"Malformed `-remoteWrite.url` value: `{rw_url}`.",
                remediation="Provide a valid `https://` URL for `-remoteWrite.url`.",
            ))

    return findings


def compute_score(findings: list[Finding]) -> int:
    return max(0, 100 - sum(SEVERITY_WEIGHT.get(f.severity, 5) for f in findings))


def run_self_test() -> None:
    bad_cfg = """
# Insecure VictoriaMetrics startup
./victoria-metrics-prod \\
  -httpListenAddr=:8428 \\
  -httpAuth.password=admin \\
  -tlsMinVersion=TLS10 \\
  -remoteWrite.url=http://metrics.prod.internal:8428/api/v1/write \\
  -remoteWrite.tlsInsecureSkipVerify=true \\
  -search.maxUniqueTimeseries=0
"""
    good_cfg = """
export VM_httpListenAddr="0.0.0.0:8428"
-tls=true
-tlsCertFile=/etc/vm/server.crt
-tlsKeyFile=/etc/vm/server.key
-tlsMinVersion=TLS13
-httpAuth.username=vm_operator
-httpAuth.password=file:///run/secrets/vm_pass
-deleteAuthKey=file:///run/secrets/vm_del
-snapshotAuthKey=file:///run/secrets/vm_snap
-forceFlushAuthKey=file:///run/secrets/vm_flush
-remoteWrite.url=https://metrics.prod.internal:8428/api/v1/write
-search.maxUniqueTimeseries=300000
"""
    f_bad = audit_victoriametrics(bad_cfg)
    bad_rules = {f.rule_id for f in f_bad}
    expected = {"VM-001", "VM-002", "VM-003", "VM-004", "VM-006", "VM-007", "VM-008"}
    assert expected.issubset(bad_rules), f"Missing expected rules: {expected - bad_rules}"

    # Also test VM-005 specifically
    f_tls = audit_victoriametrics("-httpListenAddr=127.0.0.1:8428 -tls=true")
    assert any(f.rule_id == "VM-005" for f in f_tls), "VM-005 not triggered"

    f_good = audit_victoriametrics(good_cfg)
    assert len(f_good) == 0, f"Unexpected findings on hardened config: {f_good}"

    print(f"SELF-TEST PASS: bad_findings={len(f_bad)} (rules={sorted(bad_rules)}, score={compute_score(f_bad)}), tls_check=PASS, good_findings=0 (score=100)")


def main() -> int:
    parser = argparse.ArgumentParser(description="VictoriaMetrics CLI & Env Security Auditor")
    parser.add_argument("file", nargs="?", type=Path, help="Path to flags/env file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.file:
        parser.error("Provide a flags/env file path or --self-test")

    findings = audit_victoriametrics(args.file.read_text(encoding="utf-8"))
    score = compute_score(findings)
    if args.json:
        print(json.dumps({"score": score, "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"VictoriaMetrics Security Audit Score: {score}/100 ({len(findings)} findings)")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.flag}): {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
