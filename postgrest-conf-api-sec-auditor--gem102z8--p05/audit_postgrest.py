#!/usr/bin/env python3
"""PostgREST postgrest.conf & PGRST_* API Security Auditor (gem102z8--p05).

Audits PostgREST configuration files for database TLS, credential hygiene,
JWT secret strength & audience pinning, anonymous role privilege escalation,
network/admin port exposure, CORS/OpenAPI exposure, and DoS limits.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]", "!4", "!6"}
WILDCARD_HOSTS = {"*", "*4", "*6", "0.0.0.0", "::", "[::]"}
PRIVILEGED_ROLES = {
    "postgres",
    "supabase_admin",
    "rdsadmin",
    "cloudsqlsuperuser",
    "admin",
    "superuser",
    "service_role",
    "authenticator",
    "root",
}
WEAK_SECRET_MARKERS = {
    "changeme",
    "secret",
    "password",
    "reallyreallyreallyreallyverysafe",
    "your-super-secret-jwt-token",
    "supersecret",
    "default",
    "test",
    "example",
}
SEVERITY_WEIGHTS = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 7, "LOW": 3}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str
    line: Optional[int] = None


def _strip_inline_comment_and_unquote(raw: str) -> str:
    """Parse PostgREST config value: strip unquoted # comments and unescape quotes."""
    val = raw.strip()
    if not val:
        return ""
    if val[0] in ('"', "'"):
        quote = val[0]
        out: List[str] = []
        i = 1
        escaped = False
        while i < len(val):
            ch = val[i]
            if escaped:
                out.append(ch)
                escaped = False
            elif ch == "\\" and quote == '"':
                escaped = True
            elif ch == quote:
                break
            else:
                out.append(ch)
            i += 1
        return "".join(out)
    # Unquoted: strip trailing # comment
    for i, ch in enumerate(val):
        if ch == "#" and (i == 0 or val[i - 1].isspace()):
            return val[:i].strip()
    return val.strip()


def parse_postgrest_conf(text: str) -> Tuple[Dict[str, str], Dict[str, int]]:
    """Parse postgrest.conf or PGRST_* env lines into normalized kebab-case keys."""
    cfg: Dict[str, str] = {}
    lines: Dict[str, int] = {}
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith(";"):
            continue
        if stripped.startswith("export "):
            stripped = stripped[7:].strip()
        if "=" not in stripped:
            continue
        k, v = stripped.split("=", 1)
        key = k.strip()
        if key.upper().startswith("PGRST_"):
            key = key[6:].lower().replace("_", "-")
        else:
            key = key.lower().replace("_", "-")
        cfg[key] = _strip_inline_comment_and_unquote(v)
        lines[key] = lineno
    return cfg, lines


def _is_env_ref(val: str) -> bool:
    return bool(re.match(r"^\$\([A-Za-z_][A-Za-z0-9_]*\)$", val.strip())) or bool(
        re.match(r"^\$\{[A-Za-z_][A-Za-z0-9_]*\}$", val.strip())
    ) or val.strip().startswith("@/")


def _is_loopback(host: Optional[str]) -> bool:
    if not host:
        return True
    h = host.strip().lower()
    if h in LOOPBACK_HOSTS or h.startswith("127.") or h.startswith("/"):
        return True
    return False


def audit_config(text: str) -> Dict[str, object]:
    cfg, lines = parse_postgrest_conf(text)
    findings: List[Finding] = []

    def add(rule_id: str, severity: str, key: str, msg: str, rem: str) -> None:
        findings.append(
            Finding(
                rule_id=rule_id,
                severity=severity,
                key=key,
                message=msg,
                remediation=rem,
                line=lines.get(key),
            )
        )

    # PGRST-001: db-uri TLS, plaintext credentials, superuser role
    db_uri = cfg.get("db-uri", "")
    if not db_uri:
        add(
            "PGRST-001",
            "HIGH",
            "db-uri",
            "db-uri is not configured; cannot verify database TLS or least-privilege role.",
            "Set db-uri with a dedicated authenticator role and sslmode=verify-full.",
        )
    elif not _is_env_ref(db_uri):
        try:
            parsed = urlparse(db_uri)
        except ValueError as exc:
            add(
                "PGRST-001",
                "HIGH",
                "db-uri",
                f"Malformed db-uri ({exc}); connection security cannot be guaranteed.",
                "Use a valid RFC 3986 postgres:// URI with URL-encoded credentials.",
            )
            parsed = None
        if parsed is not None:
            host = parsed.hostname or ""
            user = (parsed.username or "").lower()
            pwd = parsed.password or ""
            qs = {k.lower(): [x.lower() for x in v] for k, v in parse_qs(parsed.query).items()}
            sslmodes = qs.get("sslmode", [""])
            sslmode = sslmodes[-1]
            if any(m not in {"require", "verify-ca", "verify-full"} for m in sslmodes if m):
                sslmode = next(m for m in sslmodes if m not in {"require", "verify-ca", "verify-full"})
            if user in {"postgres", "supabase_admin", "rdsadmin", "root"}:
                add(
                    "PGRST-001",
                    "CRITICAL",
                    "db-uri",
                    f"db-uri connects as privileged database superuser '{user}'.",
                    "Use a dedicated NOINHERIT 'authenticator' role with minimal grants.",
                )
            if pwd and not _is_env_ref(pwd):
                add(
                    "PGRST-001",
                    "CRITICAL",
                    "db-uri",
                    "db-uri embeds a literal plaintext password in configuration.",
                    "Inject credentials via $(PGRST_DB_URI) or a mounted secret file (@/run/secrets/db_uri).",
                )
            if parsed.scheme not in {"postgres", "postgresql"}:
                add("PGRST-001", "HIGH", "db-uri", f"db-uri uses missing or non-PostgreSQL scheme '{parsed.scheme or 'none'}'.", "Use postgres:// or postgresql:// URI with sslmode=verify-full.")
            if host and not _is_loopback(host):
                if sslmode not in {"require", "verify-ca", "verify-full"}:
                    add(
                        "PGRST-001",
                        "CRITICAL",
                        "db-uri",
                        f"Remote database host '{host}' lacks enforced TLS (sslmode='{sslmode or 'unset'}').",
                        "Append ?sslmode=verify-full (or at minimum sslmode=require) to db-uri.",
                    )

    # PGRST-002: jwt-secret strength
    jwt_secret = cfg.get("jwt-secret", "")
    if not jwt_secret:
        add(
            "PGRST-002",
            "CRITICAL",
            "jwt-secret",
            "jwt-secret is unset; JWT authentication is disabled or unverified.",
            "Configure a >=32-byte random secret or JWKS file via @/run/secrets/jwt_secret.",
        )
    elif not _is_env_ref(jwt_secret):
        lower_s = jwt_secret.lower()
        is_jwk = False
        if jwt_secret.lstrip().startswith("{"):
            try:
                _jwk_obj = json.loads(jwt_secret)
                is_jwk = isinstance(_jwk_obj, dict) and (bool(_jwk_obj.get("kty")) or (isinstance(_jwk_obj.get("keys"), list) and len(_jwk_obj["keys"]) > 0))
            except Exception:
                is_jwk = False
        if not is_jwk:
            if len(jwt_secret) < 32 or any(m in lower_s for m in WEAK_SECRET_MARKERS):
                add(
                    "PGRST-002",
                    "CRITICAL",
                    "jwt-secret",
                    "jwt-secret is shorter than 32 bytes or matches a known placeholder.",
                    "Generate a 256-bit cryptographically random secret or asymmetric JWKS and load from secret file.",
                )

    # PGRST-003: db-anon-role privilege check
    anon_role = cfg.get("db-anon-role", "").strip().lower()
    if anon_role in PRIVILEGED_ROLES:
        add(
            "PGRST-003",
            "CRITICAL",
            "db-anon-role",
            f"db-anon-role is set to privileged role '{anon_role}', granting unauthenticated callers elevated DB access.",
            "Assign a dedicated unprivileged role (e.g. web_anon) with explicit GRANT SELECT/RLS policies.",
        )

    # PGRST-004: server-host and admin-server-port exposure
    server_host = cfg.get("server-host", "!4").strip().lower()
    if server_host in WILDCARD_HOSTS:
        add(
            "PGRST-004",
            "HIGH",
            "server-host",
            f"server-host='{server_host}' binds directly to all interfaces; PostgREST lacks built-in TLS termination.",
            "Bind server-host to 127.0.0.1 / !4 or Unix socket behind a TLS-terminating reverse proxy.",
        )
    admin_port = cfg.get("admin-server-port", "").strip()
    if admin_port and server_host in WILDCARD_HOSTS:
        add(
            "PGRST-004",
            "HIGH",
            "admin-server-port",
            f"admin-server-port={admin_port} is exposed on wildcard interface '{server_host}'.",
            "Restrict admin-server-port to loopback or internal network namespace only.",
        )

    # PGRST-005: CORS and OpenAPI exposure
    cors = cfg.get("server-cors-allowed-origins", "").strip()
    if not cors or any(tok.strip() == "*" for tok in cors.split(",")):
        add(
            "PGRST-005",
            "HIGH",
            "server-cors-allowed-origins",
            "server-cors-allowed-origins is unset or wildcard '*', allowing any web origin to query the API.",
            "Explicitly list trusted frontend origins (e.g. https://app.example.com).",
        )
    openapi_mode = cfg.get("openapi-mode", "follow-privileges").strip().lower()
    if openapi_mode == "ignore-privileges":
        add(
            "PGRST-005",
            "HIGH",
            "openapi-mode",
            "openapi-mode='ignore-privileges' exposes full internal schema metadata regardless of caller role.",
            "Set openapi-mode = 'disabled' in production or 'follow-privileges' with strict anon grants.",
        )

    # PGRST-006: max-rows and pool DoS bounds
    max_rows_raw = cfg.get("max-rows", "").strip()
    if not max_rows_raw:
        add(
            "PGRST-006",
            "MEDIUM",
            "max-rows",
            "max-rows is unset; single GET requests can dump entire tables (memory/bandwidth DoS).",
            "Set max-rows = 500 (or <= 1000) and enforce keyset pagination.",
        )
    else:
        try:
            mr = int(max_rows_raw)
            if mr <= 0 or mr > 1000:
                add(
                    "PGRST-006",
                    "MEDIUM",
                    "max-rows",
                    f"max-rows={mr} exceeds safe pagination cap (1..1000).",
                    "Cap max-rows to <= 1000 to prevent large response amplification.",
                )
        except ValueError:
            add(
                "PGRST-006",
                "MEDIUM",
                "max-rows",
                f"max-rows='{max_rows_raw}' is not a valid integer.",
                "Set max-rows to a positive integer <= 1000.",
            )

    # PGRST-007: jwt-aud and db-schemas hygiene
    if not cfg.get("jwt-aud", "").strip():
        add(
            "PGRST-007",
            "MEDIUM",
            "jwt-aud",
            "jwt-aud is unset; tokens minted for other services sharing the same issuer/key may be replayed.",
            "Pin jwt-aud to this API's canonical audience identifier.",
        )
    schemas = [s.strip().lower() for s in cfg.get("db-schemas", "public").split(",") if s.strip()]
    if any(s in {"pg_catalog", "information_schema"} for s in schemas):
        add(
            "PGRST-007",
            "HIGH",
            "db-schemas",
            f"db-schemas exposes system catalog schema(s): {schemas}.",
            "Expose only a dedicated 'api' schema containing views and RPC functions.",
        )

    # PGRST-008: db-plan-enabled & verbose logging
    if cfg.get("db-plan-enabled", "false").strip().lower() == "true":
        add(
            "PGRST-008",
            "MEDIUM",
            "db-plan-enabled",
            "db-plan-enabled=true allows callers to request PostgreSQL EXPLAIN plans, leaking schema/index internals.",
            "Disable db-plan-enabled in production (db-plan-enabled = false).",
        )
    if cfg.get("log-level", "error").strip().lower() in {"debug", "info"}:
        add(
            "PGRST-008",
            "LOW",
            "log-level",
            f"log-level='{cfg.get('log-level')}' may log sensitive request/SQL metadata in production.",
            "Set log-level = 'warn' or 'error' in production.",
        )

    penalty = sum(SEVERITY_WEIGHTS.get(f.severity, 0) for f in findings)
    score = max(0, 100 - penalty)
    return {
        "score": score,
        "risk_level": "CRITICAL" if any(f.severity == "CRITICAL" for f in findings) else (
            "HIGH" if any(f.severity == "HIGH" for f in findings) else (
                "MEDIUM" if any(f.severity == "MEDIUM" for f in findings) else "LOW"
            )
        ),
        "finding_count": len(findings),
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> None:
    insecure = """
    # Vulnerable production postgrest.conf
    db-uri = "postgres://postgres:Sup3rSecret#1@db.prod.internal:5432/app?sslmode=disable"
    db-schemas = "public, pg_catalog"
    db-anon-role = "postgres"
    jwt-secret = "reallyreallyreallyreallyverysafe"
    server-host = "*"
    admin-server-port = 3001
    openapi-mode = "ignore-privileges"
    db-plan-enabled = true
    log-level = "debug"
    """
    r_bad = audit_config(insecure)
    ids_bad = {f["rule_id"] for f in r_bad["findings"]}
    for expected in ("PGRST-001", "PGRST-002", "PGRST-003", "PGRST-004", "PGRST-005", "PGRST-006", "PGRST-007", "PGRST-008"):
        assert expected in ids_bad, f"Missing {expected} in insecure fixture: {ids_bad}"
    assert r_bad["score"] == 0, f"Expected score 0, got {r_bad['score']}"

    hardened = """
    db-uri = "$(PGRST_DB_URI)"
    db-schemas = "api"
    db-anon-role = "web_anon"
    jwt-secret = "@/run/secrets/pgrst_jwks.json"
    jwt-aud = "https://api.example.com"
    server-host = "127.0.0.1"
    server-cors-allowed-origins = "https://app.example.com"
    openapi-mode = "disabled"
    max-rows = 500
    db-plan-enabled = false
    log-level = "warn"
    """
    r_good = audit_config(hardened)
    assert r_good["finding_count"] == 0 and r_good["score"] == 100, f"Hardened fixture failed: {r_good}"

    # Edge case: quoted # inside value + PGRST_ env format + invalid URI
    edge = """
    export PGRST_DB_URI="postgres://authenticator:abc#123@10.0.0.5:5432/app" # trailing comment
    PGRST_JWT_SECRET="short"
    PGRST_DB_ANON_ROLE="web_anon"
    """
    r_edge = audit_config(edge)
    assert any(f["rule_id"] == "PGRST-001" for f in r_edge["findings"])
    assert any(f["rule_id"] == "PGRST-002" for f in r_edge["findings"])

    # Malformed URI edge case (unbracketed IPv6)
    bad_uri = 'db-uri = "postgres://user:pass@2001:db8::1:5432/db"\njwt-secret = "@/run/secrets/k"\n'
    r_mal = audit_config(bad_uri)
    assert any(f["rule_id"] == "PGRST-001" for f in r_mal["findings"])

    print(
        f"POSTGREST_AUDIT_SELF_TEST PASS | insecure_findings={r_bad['finding_count']} "
        f"| hardened_score={r_good['score']} | edge_findings={r_edge['finding_count']}"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit PostgREST postgrest.conf / PGRST_* configuration.")
    ap.add_argument("config_file", nargs="?", help="Path to postgrest.conf or .env file")
    ap.add_argument("--json", action="store_true", help="Emit JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = ap.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.config_file:
        ap.error("Provide a config_file path or pass --self-test.")

    text = Path(args.config_file).read_text(encoding="utf-8")
    report = audit_config(text)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"PostgREST Security Score: {report['score']}/100 ({report['risk_level']})")
        for f in report["findings"]:
            loc = f" (line {f['line']})" if f["line"] else ""
            print(f"  [{f['severity']}] {f['rule_id']} {f['key']}{loc}: {f['message']}")
            print(f"      Fix: {f['remediation']}")
    return 1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in report["findings"]) else 0


if __name__ == "__main__":
    sys.exit(main())
