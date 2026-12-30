"""Offline Fluent Bit fluent-bit.conf Security Auditor (V2 Red-Team Hardened)."""
from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

RULE_CATALOG = {
    "FLUENTBIT-HTTP-001": "Embedded HTTP_Server exposed on non-loopback address (CVE-2024-4323 risk).",
    "FLUENTBIT-TLS-001": "Output plugin disables TLS or tls.verify.",
    "FLUENTBIT-BUF-001": "Input plugin lacks Mem_Buf_Limit or filesystem buffering.",
    "FLUENTBIT-CRED-001": "Hardcoded credential in Fluent Bit configuration.",
    "FLUENTBIT-INPUT-001": "Network INPUT plugin (forward/http/syslog/opentelemetry) lacks TLS or Shared_Key.",
    "FLUENTBIT-FILE-001": "out_file plugin writes to sensitive directory or uses path traversal (CVE-2025-12972).",
}

STRICT_ENV_RE = re.compile(r"^\$\{[A-Za-z_][A-Za-z0-9_]*\}$")
NET_INPUTS = {"forward", "http", "syslog", "opentelemetry", "splunk", "prometheus_remote_write"}
CRED_KEYS = {"http_passwd", "password", "api_key", "shared_key", "aws_secret_access_key", "http_token", "tls.key_passwd"}


def _unquote(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
        return v[1:-1]
    return v


def _is_loopback(addr: str) -> bool:
    host = _unquote(addr).strip("[]").lower()
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def audit_fluentbit_conf(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    sections: List[Tuple[str, int, Dict[str, Tuple[int, str]]]] = []
    cur_sec = None
    cur_ln = 1
    cur_kv: Dict[str, Tuple[int, str]] = {}

    for idx, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        m = re.match(r"^\[([A-Za-z_]+)\]$", s)
        if m:
            if cur_sec is not None:
                sections.append((cur_sec, cur_ln, cur_kv))
            cur_sec = m.group(1).upper()
            cur_ln = idx
            cur_kv = {}
            continue
        parts = s.split(None, 1)
        if len(parts) == 2 and cur_sec is not None:
            cur_kv[parts[0].lower()] = (idx, _unquote(parts[1]))
    if cur_sec is not None:
        sections.append((cur_sec, cur_ln, cur_kv))

    for sec, sln, kv in sections:
        if sec == "SERVICE":
            http_on = kv.get("http_server", (sln, "Off"))[1].lower() in ("on", "true", "1")
            http_listen = kv.get("http_listen", (sln, "0.0.0.0"))[1]
            if http_on and not _is_loopback(http_listen):
                findings.append({
                    "rule_id": "FLUENTBIT-HTTP-001",
                    "severity": "CRITICAL",
                    "line": kv.get("http_server", (sln, ""))[0],
                    "message": f"HTTP_Server On listening on non-loopback '{http_listen}' (CVE-2024-4323 exposure).",
                })
        elif sec == "INPUT":
            name = kv.get("name", (sln, ""))[1].lower()
            if "mem_buf_limit" not in kv and kv.get("storage.type", (sln, ""))[1].lower() != "filesystem":
                findings.append({
                    "rule_id": "FLUENTBIT-BUF-001",
                    "severity": "MEDIUM",
                    "line": sln,
                    "message": f"INPUT '{name}' lacks Mem_Buf_Limit or filesystem buffering.",
                })
            if name in NET_INPUTS:
                tls_on = kv.get("tls", (sln, "Off"))[1].lower() in ("on", "true", "1")
                listen = kv.get("listen", (sln, "0.0.0.0"))[1]
                has_key = "shared_key" in kv or "security.users" in kv
                if not _is_loopback(listen) and (not tls_on or (name == "forward" and not has_key)):
                    findings.append({
                        "rule_id": "FLUENTBIT-INPUT-001",
                        "severity": "HIGH",
                        "line": sln,
                        "message": f"Network INPUT '{name}' on '{listen}' lacks TLS or authentication (CVE-2025-12969).",
                    })
        elif sec == "OUTPUT":
            name = kv.get("name", (sln, ""))[1].lower()
            if name == "file":
                path_v = kv.get("path", (sln, ""))[1]
                file_v = kv.get("file", (sln, ""))[1]
                if ".." in path_v or ".." in file_v or path_v.startswith(("/etc", "/root", "/proc", "/sys", "/tmp")) or not file_v:
                    findings.append({
                        "rule_id": "FLUENTBIT-FILE-001",
                        "severity": "HIGH",
                        "line": sln,
                        "message": "out_file plugin writes to sensitive/traversal path or omits explicit File (CVE-2025-12972).",
                    })
            elif name not in ("stdout", "null", "exit"):
                tls_on = kv.get("tls", (sln, "Off"))[1].lower() in ("on", "true", "1")
                verify_v = kv.get("tls.verify", (sln, "On"))[1].lower()
                if not tls_on:
                    findings.append({
                        "rule_id": "FLUENTBIT-TLS-001",
                        "severity": "HIGH",
                        "line": sln,
                        "message": f"OUTPUT '{name}' has TLS disabled.",
                    })
                elif verify_v in ("off", "false", "0"):
                    findings.append({
                        "rule_id": "FLUENTBIT-TLS-001",
                        "severity": "HIGH",
                        "line": kv["tls.verify"][0],
                        "message": f"OUTPUT '{name}' disables tls.verify.",
                    })
        for ck in CRED_KEYS:
            if ck in kv:
                cln, cv = kv[ck]
                if cv and not STRICT_ENV_RE.match(cv):
                    findings.append({
                        "rule_id": "FLUENTBIT-CRED-001",
                        "severity": "HIGH",
                        "line": cln,
                        "message": f"Hardcoded or default-fallback credential in '{ck}'; use strict ${{ENV_VAR}}.",
                    })

    return findings


def main() -> None:
    ap = argparse.ArgumentParser(description="Fluent Bit fluent-bit.conf Security Auditor (V2)")
    ap.add_argument("config", type=Path)
    ap.add_argument("--format", choices=["json", "text"], default="json")
    args = ap.parse_args()
    findings = audit_fluentbit_conf(args.config.read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] L{f['line']} {f['rule_id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0)


if __name__ == "__main__":
    main()
