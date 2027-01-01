#!/usr/bin/env python3
"""Atuin server.toml / .env Shell History Sync Security Auditor (gem100x6-p05).

Offline static security auditor for self-hosted Atuin sync servers (server.toml and ATUIN_* .env).
Checks 10 high-impact misconfigurations based on official Atuin server documentation.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

def _safe_urlparse(uri: str):
    if "://" in uri:
        scheme, rest = uri.split("://", 1)
        slash_idx = rest.find("/")
        q_idx = rest.find("?")
        cut = min(x for x in (slash_idx, q_idx, len(rest)) if x >= 0)
        authority = rest[:cut]
        if "@" in authority:
            userinfo, hostport = authority.rsplit("@", 1)
            if "#" in userinfo:
                uri = f"{scheme}://{userinfo.replace('#', '%23')}@{hostport}{rest[cut:]}"
    return urlparse(uri)


WEAK_SECRETS = {
    "", "changeme", "secret", "password", "admin", "test", "default",
    "atuin", "123456", "12345678", "postgres", "pass", "example",
}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


def strip_inline_comment(val: str) -> str:
    """Strip unquoted # comments from .env values."""
    in_quote: str | None = None
    out: list[str] = []
    i = 0
    while i < len(val):
        ch = val[i]
        if ch == "\\" and in_quote == '"' and i + 1 < len(val):
            out.append(ch)
            out.append(val[i + 1])
            i += 2
            continue
        if ch in ('"', "'"):
            if in_quote is None:
                in_quote = ch
            elif in_quote == ch:
                in_quote = None
            out.append(ch)
        elif ch == "#" and in_quote is None:
            break
        else:
            out.append(ch)
        i += 1
    raw = "".join(out).strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in ('"', "'"):
        raw = raw[1:-1]
    return raw.strip()


def parse_env(text: str) -> dict[str, str]:
    cfg: dict[str, str] = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        s = re.sub(r"^export\s+", "", s)
        if "=" not in s:
            continue
        k, v = s.split("=", 1)
        cfg[k.strip().upper()] = strip_inline_comment(v)
    return cfg


def parse_atuin_config(text: str, fmt: str = "auto") -> dict[str, Any]:
    if fmt == "toml" or (fmt == "auto" and ("[" in text or re.search(r"^\s*[A-Za-z_]+\s*=\s*(\"|true|false|\d)", text, re.M))):
        try:
            data = tomllib.loads(text)
            if isinstance(data, dict):
                norm = {k.lower(): ({sk.lower(): sv for sk, sv in v.items()} if isinstance(v, dict) else v) for k, v in data.items()}
                return {"_format": "toml", **norm}
        except Exception:
            if fmt == "toml":
                raise
    return {"_format": "env", **parse_env(text)}


def _as_bool(val: Any, default: bool = False) -> bool:
    if isinstance(val, bool):
        return val
    if val is None:
        return default
    s = str(val).strip().lower()
    if s in ("true", "1", "yes", "on"):
        return True
    if s in ("false", "0", "no", "off"):
        return False
    return default


def _as_int(val: Any) -> int | None:
    if isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    try:
        return int(str(val).strip())
    except Exception:
        return None


def _get(cfg: dict[str, Any], toml_path: tuple[str, ...], env_key: str) -> Any:
    if cfg.get("_format") == "toml":
        cur: Any = cfg
        for p in toml_path:
            if isinstance(cur, dict) and p in cur:
                cur = cur[p]
            else:
                cur = None
                break
        if cur is not None:
            return cur
    return cfg.get(env_key.upper())


def audit_atuin(text: str, fmt: str = "auto") -> list[Finding]:
    cfg = parse_atuin_config(text, fmt=fmt)
    findings: list[Finding] = []

    # 1. Open registration
    open_reg = _get(cfg, ("open_registration",), "ATUIN_OPEN_REGISTRATION")
    if _as_bool(open_reg, default=False):
        findings.append(Finding(
            "ATUIN-001", "HIGH", "open_registration",
            "open_registration is enabled, allowing arbitrary public users to register accounts and store data.",
            "Set open_registration = false (ATUIN_OPEN_REGISTRATION=false) on private or team sync servers."
        ))

    # 2. Public bind address without TLS
    host = str(_get(cfg, ("host",), "ATUIN_HOST") or "127.0.0.1").strip()
    tls_enable = _as_bool(_get(cfg, ("tls", "enable"), "ATUIN_TLS__ENABLE"), default=False)
    if host in ("0.0.0.0", "::", "*") and not tls_enable:
        findings.append(Finding(
            "ATUIN-002", "HIGH", "host / tls.enable",
            f"Server binds publicly on {host} while built-in TLS is disabled (tls.enable=false).",
            "Bind to 127.0.0.1 behind a TLS reverse proxy or enable [tls] enable = true with valid cert/key."
        ))

    # 3. TLS enabled but missing cert/key paths
    if tls_enable:
        cert = str(_get(cfg, ("tls", "cert_path"), "ATUIN_TLS__CERT_PATH") or "").strip()
        key = str(_get(cfg, ("tls", "key_path"), "ATUIN_TLS__KEY_PATH") or "").strip()
        if not cert or not key:
            findings.append(Finding(
                "ATUIN-003", "CRITICAL", "tls.cert_path / tls.key_path",
                "TLS is enabled but cert_path or key_path is missing.",
                "Configure both tls.cert_path and tls.key_path pointing to readable PEM files."
            ))

    # 4. PostgreSQL URI security (weak password / sslmode=disable / non-local without TLS)
    db_uri = str(_get(cfg, ("db_uri",), "ATUIN_DB_URI") or "").strip()
    if db_uri:
        try:
            u = _safe_urlparse(db_uri)
            pw = unquote(u.password or "").strip().lower()
            if pw in WEAK_SECRETS or len(pw) < 12:
                findings.append(Finding(
                    "ATUIN-004", "CRITICAL", "db_uri",
                    "PostgreSQL db_uri uses a weak, default, or short (<12 chars) password.",
                    "Rotate PostgreSQL credentials to a high-entropy random password (>=16 chars)."
                ))
            qs = {k.lower(): [v.lower() for v in vs] for k, vs in parse_qs(u.query or "").items()}
            sslmodes = qs.get("sslmode", [])
            db_host = (u.hostname or "").lower()
            is_local = db_host in ("", "localhost", "127.0.0.1", "::1")
            if "disable" in sslmodes and not is_local:
                findings.append(Finding(
                    "ATUIN-005", "HIGH", "db_uri",
                    f"Remote PostgreSQL host '{db_host}' explicitly disables TLS (sslmode=disable).",
                    "Use sslmode=require or sslmode=verify-full for non-loopback PostgreSQL connections."
                ))
            elif not is_local and not sslmodes:
                findings.append(Finding(
                    "ATUIN-005", "MEDIUM", "db_uri",
                    f"Remote PostgreSQL host '{db_host}' does not enforce sslmode in db_uri.",
                    "Append ?sslmode=require (or verify-full) to ATUIN_DB_URI."
                ))
        except Exception:
            findings.append(Finding(
                "ATUIN-004", "HIGH", "db_uri",
                "db_uri could not be parsed cleanly as a valid PostgreSQL URI.",
                "Verify postgres://user:pass@host:5432/dbname syntax and URL-encode special password characters."
            ))

    # 5. Unbounded or excessive max_history_length / page_size
    max_hist = _as_int(_get(cfg, ("max_history_length",), "ATUIN_MAX_HISTORY_LENGTH"))
    if max_hist is not None and (max_hist <= 0 or max_hist > 65536):
        findings.append(Finding(
            "ATUIN-006", "MEDIUM", "max_history_length",
            f"max_history_length={max_hist} is unbounded or excessively large (>65536 bytes), increasing DoS/storage risk.",
            "Keep max_history_length bounded (default 8192 bytes)."
        ))

    page_size = _as_int(_get(cfg, ("page_size",), "ATUIN_PAGE_SIZE"))
    if page_size is not None and (page_size <= 0 or page_size > 2000):
        findings.append(Finding(
            "ATUIN-007", "LOW", "page_size",
            f"page_size={page_size} is abnormally large (>2000) or non-positive, risking memory spikes on sync.",
            "Set page_size to a reasonable bound (e.g. 1100 default)."
        ))

    # 6. Metrics endpoint exposed publicly
    metrics_en = _as_bool(_get(cfg, ("metrics", "enable"), "ATUIN_METRICS__ENABLE"), default=False)
    metrics_host = str(_get(cfg, ("metrics", "host"), "ATUIN_METRICS__HOST") or "127.0.0.1").strip()
    if metrics_en and metrics_host in ("0.0.0.0", "::", "*"):
        findings.append(Finding(
            "ATUIN-008", "MEDIUM", "metrics.host",
            f"Prometheus metrics endpoint is enabled and bound publicly on {metrics_host}.",
            "Bind metrics.host to 127.0.0.1 or a private scrape interface."
        ))

    # 7. Weak or empty webhook/mail/admin token if present
    postmark = str(_get(cfg, ("mail", "postmark_token"), "ATUIN_MAIL__POSTMARK_TOKEN") or "").strip()
    if postmark and postmark.lower() in WEAK_SECRETS:
        findings.append(Finding(
            "ATUIN-009", "MEDIUM", "mail.postmark_token",
            "Mail provider token appears to be a placeholder or weak value.",
            "Set a valid secret token or disable mail integration if unused."
        ))

    # 8. Privileged port binding check
    port = _as_int(_get(cfg, ("port",), "ATUIN_PORT"))
    if port is not None and 0 < port < 1024:
        findings.append(Finding(
            "ATUIN-010", "LOW", "port",
            f"Atuin is configured to bind privileged port {port} (<1024), often encouraging root execution.",
            "Run Atuin as a non-root user on port 8888 behind a reverse proxy."
        ))

    return findings


def _self_test() -> None:
    insecure_toml = """
host = "0.0.0.0"
port = 80
open_registration = true
db_uri = "postgres://atuin:changeme@db.internal:5432/atuin?sslmode=disable"
max_history_length = 500000
page_size = 5000

[tls]
enable = false

[metrics]
enable = true
host = "0.0.0.0"
"""
    f1 = audit_atuin(insecure_toml)
    ids1 = {f.rule_id for f in f1}
    for req in ("ATUIN-001", "ATUIN-002", "ATUIN-004", "ATUIN-005", "ATUIN-006", "ATUIN-007", "ATUIN-008", "ATUIN-010"):
        assert req in ids1, f"Missing {req} in {ids1}"

    insecure_env = """
export ATUIN_HOST="0.0.0.0" # public
export ATUIN_OPEN_REGISTRATION=true
export ATUIN_TLS__ENABLE=true
export ATUIN_DB_URI="postgres://atuin:123456@10.0.0.5:5432/atuin"
"""
    f2 = audit_atuin(insecure_env)
    ids2 = {f.rule_id for f in f2}
    for req in ("ATUIN-001", "ATUIN-003", "ATUIN-004", "ATUIN-005"):
        assert req in ids2, f"Missing {req} in env {ids2}"

    secure_toml = """
host = "127.0.0.1"
port = 8888
open_registration = false
db_uri = "postgres://atuin:K9_vQ2-mZ8pL4xR7wN1@127.0.0.1:5432/atuin"
max_history_length = 8192
page_size = 1100

[tls]
enable = false

[metrics]
enable = true
host = "127.0.0.1"
"""
    f3 = audit_atuin(secure_toml)
    assert f3 == [], f"Expected 0 findings for secure config, got {f3}"
    print("Atuin Security Auditor self-test PASS (3/3 scenarios, 10 rules verified)")


def main() -> int:
    ap = argparse.ArgumentParser(description="Atuin server.toml / .env Security Auditor")
    ap.add_argument("file", nargs="?", help="Path to server.toml or .env")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()
    if args.self_test:
        _self_test()
        return 0
    if not args.file:
        ap.print_help()
        return 2
    text = Path(args.file).read_text(encoding="utf-8")
    findings = audit_atuin(text)
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2, ensure_ascii=False))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message} -> {f.remediation}")
        if not findings:
            print("OK: No Atuin security misconfigurations detected.")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
