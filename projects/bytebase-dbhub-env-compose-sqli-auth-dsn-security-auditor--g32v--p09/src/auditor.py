"""Bytebase DBHub MCP Server offline security auditor (CVE-2026-79536 / GHSA-g895-64w3-7fgh)."""
from __future__ import annotations
import re
from pathlib import Path
from typing import List
from .engine import (
    Finding, parse_env_file, extract_compose_services, extract_service_env,
    resolve_var, parse_semver, is_weak_secret, is_port_public,
)


def _is_vulnerable_dbhub(image: str) -> bool:
    if ":" not in image:
        return True
    tag = image.rsplit(":", 1)[1].split("@", 1)[0].strip().lower()
    if tag in ("latest", "1", "1.2"):
        return True
    sv = parse_semver(tag)
    if not sv:
        return False
    maj, min_, pat, _ = sv
    return (maj, min_, pat) <= (1, 2, 0)


def _check_dsn(dsn: str, fname: str, line: int, findings: List[Finding]):
    if not dsn:
        return
    if re.search(r"sslmode=(disable|allow|prefer)", dsn, re.I):
        findings.append(Finding(
            "DBHUB-003", "high", "Database DSN disables or weakens TLS (sslmode=disable/allow/prefer)",
            fname, line, "sslmode insecure in DSN",
            "Enforce sslmode=verify-full or sslmode=require in DSN.",
        ))
    if re.search(r"://(root|postgres|sa|admin):", dsn, re.I):
        findings.append(Finding(
            "DBHUB-004", "critical", "Database DSN uses superuser/root credentials (amplifies CVE-2026-79536 SQLi)",
            fname, line, "privileged DB user in DSN",
            "Use a dedicated least-privilege read-only database role for DBHub.",
            "CVE-2026-79536",
        ))


def audit_directory(target: Path) -> List[Finding]:
    findings: List[Finding] = []
    env_raw = parse_env_file(target / ".env")
    env_flat = {k: v for k, (v, _) in env_raw.items()}

    for cname in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
        cpath = target / cname
        if not cpath.is_file():
            continue
        services, lmap = extract_compose_services(cpath)
        for sname, svc in services.items():
            if not isinstance(svc, dict):
                continue
            line = lmap.get(sname, 1)
            img = resolve_var(str(svc.get("image", "")), env_flat)
            s_env = {**env_flat, **extract_service_env(svc, target)}
            cmd = svc.get("command", "")
            cmd_str = " ".join(cmd) if isinstance(cmd, list) else str(cmd)
            if "dbhub" in img.lower():
                if _is_vulnerable_dbhub(img):
                    findings.append(Finding(
                        "DBHUB-001", "critical",
                        "Vulnerable Bytebase DBHub image (<= 1.2.0, CVE-2026-79536 SQL injection)",
                        cname, line, f"image={img}",
                        "Upgrade bytebase/dbhub past 1.2.0 and enforce readonly mode.",
                        "CVE-2026-79536",
                    ))
                readonly = s_env.get("READONLY", "").lower() in ("true", "1") or "--readonly" in cmd_str
                if not readonly:
                    findings.append(Finding(
                        "DBHUB-002", "high",
                        "DBHub not restricted to --readonly mode (increases CVE-2026-79536 SQLi blast radius)",
                        cname, line, "missing READONLY=true or --readonly",
                        "Enable --readonly / READONLY=true for MCP database inspection.",
                        "CVE-2026-79536",
                    ))
                _check_dsn(s_env.get("DSN", ""), cname, line, findings)
                for p in (svc.get("ports") or []):
                    if is_port_public(p):
                        findings.append(Finding(
                            "DBHUB-005", "high", "DBHub HTTP/SSE transport exposed on 0.0.0.0",
                            cname, line, f"port={p}",
                            "Bind DBHub HTTP transport to 127.0.0.1 or use stdio transport.",
                        ))
                if "--transport" in cmd_str and "http" in cmd_str and is_weak_secret(s_env.get("DBHUB_API_KEY", s_env.get("API_KEY", "")), min_len=24):
                    findings.append(Finding(
                        "DBHUB-006", "high", "DBHub HTTP transport missing strong API key",
                        cname, line, "DBHUB_API_KEY missing or < 24 chars",
                        "Protect HTTP/SSE endpoints with a strong bearer token/API key.",
                    ))

    toml_path = target / "dbhub.toml"
    if toml_path.is_file():
        for idx, raw in enumerate(toml_path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            if "dsn" in raw.lower() and "=" in raw:
                _check_dsn(raw, "dbhub.toml", idx, findings)
            if re.search(r"readonly\s*=\s*false", raw, re.I):
                findings.append(Finding(
                    "DBHUB-007", "high", "readonly = false in dbhub.toml",
                    "dbhub.toml", idx, raw.strip(),
                    "Set readonly = true for all read-only MCP tool sources.",
                    "CVE-2026-79536",
                ))
    return findings
