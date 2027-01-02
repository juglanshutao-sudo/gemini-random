"""Bytebase DBHub MCP Server offline security auditor (V2 Hardened — CVE-2026-79536 / GHSA-g895-64w3-7fgh)."""
from __future__ import annotations
import re
import shlex
import tomllib
from pathlib import Path
from typing import List
from .engine import (
    Finding, parse_env_file, extract_compose_services, extract_service_env,
    compose_files_in, extract_image_tag, resolve_var, parse_semver, is_weak_secret, is_port_public,
)


def _is_vulnerable_dbhub(image: str) -> bool:
    tag = extract_image_tag(image)
    if tag is None or tag in ("latest", "1", "1.2"):
        return True
    sv = parse_semver(tag)
    if not sv:
        return True
    maj, min_, pat, _ = sv
    return (maj, min_, pat) <= (1, 2, 0)


def _check_dsn(dsn: str, fname: str, line: int, findings: List[Finding]):
    if not dsn or "://" not in dsn:
        return
    low = dsn.lower()
    if re.search(r"(sslmode=(disable|allow|prefer)|ssl=false|tls=(false|skip-verify)|encrypt=false)", low):
        findings.append(Finding(
            "DBHUB-003", "high", "Database DSN disables or weakens TLS",
            fname, line, "insecure TLS parameter in DSN",
            "Enforce sslmode=verify-full / ssl=true / tls=true in DSN.",
        ))
    elif low.startswith(("postgres://", "postgresql://")) and "sslmode=" not in low:
        findings.append(Finding(
            "DBHUB-003", "high", "PostgreSQL DSN omits explicit sslmode (defaults to prefer/opportunistic)",
            fname, line, "missing sslmode in Postgres DSN",
            "Add sslmode=require or sslmode=verify-full to PostgreSQL DSN.",
        ))
    if re.search(r"://([^:@/]*?(root|postgres|sa|admin)[^:@/]*):", low):
        findings.append(Finding(
            "DBHUB-004", "critical", "Database DSN uses privileged/admin credentials (amplifies CVE-2026-79536 SQLi)",
            fname, line, "privileged DB user in DSN",
            "Use a dedicated least-privilege read-only database role for DBHub.",
            "CVE-2026-79536",
        ))


def _is_readonly_enabled(cmd_tokens: List[str], s_env: dict) -> bool:
    for tok in cmd_tokens:
        low = tok.lower()
        if low in ("--readonly", "--readonly=true", "--readonly=1"):
            return True
        if low in ("--readonly=false", "--readonly=0"):
            return False
    return s_env.get("READONLY", "").lower() in ("true", "1")


def _uses_network_transport(cmd_tokens: List[str], s_env: dict) -> bool:
    t_env = s_env.get("TRANSPORT", s_env.get("DBHUB_TRANSPORT", "")).lower()
    if t_env in ("http", "sse"):
        return True
    for i, tok in enumerate(cmd_tokens):
        low = tok.lower()
        if low in ("--transport=http", "--transport=sse"):
            return True
        if low == "--transport" and i + 1 < len(cmd_tokens) and cmd_tokens[i + 1].lower() in ("http", "sse"):
            return True
    return False


def audit_directory(target: Path) -> List[Finding]:
    findings: List[Finding] = []
    env_flat = {k: v for k, (v, _) in parse_env_file(target / ".env").items()}

    for cpath in compose_files_in(target):
        cname = cpath.name
        services, lmap = extract_compose_services(cpath)
        for sname, svc in services.items():
            if not isinstance(svc, dict):
                continue
            line = lmap.get(f"{sname}.image", lmap.get(sname, 1))
            img = resolve_var(str(svc.get("image", "")), env_flat)
            s_env = {**env_flat, **extract_service_env(svc, target)}
            cmd = svc.get("command", "")
            cmd_tokens = [str(c) for c in cmd] if isinstance(cmd, list) else shlex.split(str(cmd)) if cmd else []

            if "dbhub" in img.lower():
                if _is_vulnerable_dbhub(img):
                    findings.append(Finding(
                        "DBHUB-001", "critical",
                        "Vulnerable Bytebase DBHub image (<= 1.2.0, CVE-2026-79536 SQL injection)",
                        cname, line, f"image={img}",
                        "Upgrade bytebase/dbhub past 1.2.0 and enforce readonly mode.",
                        "CVE-2026-79536",
                    ))
                if not _is_readonly_enabled(cmd_tokens, s_env):
                    findings.append(Finding(
                        "DBHUB-002", "high",
                        "DBHub not restricted to --readonly mode (increases CVE-2026-79536 SQLi blast radius)",
                        cname, lmap.get(f"{sname}.command", line), "missing READONLY=true or --readonly",
                        "Enable --readonly / READONLY=true for MCP database inspection.",
                        "CVE-2026-79536",
                    ))
                for k, v in s_env.items():
                    if k == "DSN" or k.endswith("_DSN"):
                        _check_dsn(resolve_var(v, s_env), cname, lmap.get(f"{sname}.environment", line), findings)
                for p in (svc.get("ports") or []):
                    if is_port_public(p, s_env):
                        findings.append(Finding(
                            "DBHUB-005", "high", "DBHub HTTP/SSE transport exposed on 0.0.0.0",
                            cname, lmap.get(f"{sname}.ports", line), f"port={p}",
                            "Bind DBHub HTTP transport to 127.0.0.1 or use stdio transport.",
                        ))
                if _uses_network_transport(cmd_tokens, s_env) and is_weak_secret(s_env.get("DBHUB_API_KEY", s_env.get("API_KEY", "")), min_len=24):
                    findings.append(Finding(
                        "DBHUB-006", "high", "DBHub HTTP/SSE transport missing strong API key",
                        cname, lmap.get(f"{sname}.environment", line), "DBHUB_API_KEY missing or < 24 chars",
                        "Protect HTTP/SSE endpoints with a strong bearer token/API key.",
                    ))

    toml_path = target / "dbhub.toml"
    if toml_path.is_file():
        try:
            tdata = tomllib.loads(toml_path.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            tdata = {}
        sources = tdata.get("sources") if isinstance(tdata.get("sources"), list) else [tdata]
        for src in sources:
            if not isinstance(src, dict):
                continue
            if isinstance(src.get("dsn"), str):
                _check_dsn(resolve_var(src["dsn"], env_flat), "dbhub.toml", 1, findings)
            if src.get("readonly") is False:
                findings.append(Finding(
                    "DBHUB-007", "high", "readonly = false in dbhub.toml",
                    "dbhub.toml", 1, "readonly = false",
                    "Set readonly = true for all read-only MCP tool sources.",
                    "CVE-2026-79536",
                ))
    return findings
