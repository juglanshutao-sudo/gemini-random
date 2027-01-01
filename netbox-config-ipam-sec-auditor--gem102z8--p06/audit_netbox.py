#!/usr/bin/env python3
"""NetBox configuration.py IPAM/DCIM Security Auditor (gem102z8--p06).

Safely inspects NetBox Python configuration files using Python's `ast` module
(never executing untrusted config code) to detect DEBUG exposure, weak SECRET_KEY,
wildcard ALLOWED_HOSTS, unencrypted DB/Redis links, unauthenticated IPAM access,
and permissive cookie/CORS/remote-auth settings.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

LOOPBACK_HOSTS = {"", "localhost", "127.0.0.1", "::1", "[::1]"}
WEAK_SECRET_MARKERS = {"changeme", "dummy", "secret", "insecure", "replace", "netbox", "example"}
SEVERITY_WEIGHTS = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 7, "LOW": 3}


@dataclass
class Finding:
    rule_id: str
    severity: str
    setting: str
    message: str
    remediation: str
    line: Optional[int] = None


class EnvRef:
    """Sentinel representing an environment-variable lookup (e.g. os.environ.get(...))."""

    def __init__(self, expr: str) -> None:
        self.expr = expr


def _is_env_call(node: ast.AST) -> bool:
    if isinstance(node, ast.Subscript):
        if isinstance(node.value, ast.Attribute) and node.value.attr == "environ":
            return True
        if isinstance(node.value, ast.Name) and node.value.id == "environ":
            return True
    if isinstance(node, ast.Call):
        fn = node.func
        if isinstance(fn, ast.Attribute):
            if fn.attr == "getenv" and isinstance(fn.value, ast.Name) and fn.value.id == "os":
                return True
            if fn.attr == "get":
                if isinstance(fn.value, ast.Attribute) and fn.value.attr == "environ":
                    return True
                if isinstance(fn.value, ast.Name) and fn.value.id == "environ":
                    return True
        if isinstance(fn, ast.Name) and fn.id in {"getenv", "read_secret"}:
            return True
    return False


def _safe_eval(node: ast.AST) -> Any:
    if _is_env_call(node):
        return EnvRef(ast.unparse(node) if hasattr(ast, "unparse") else "env")
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        return [_safe_eval(elt) for elt in node.elts]
    if isinstance(node, ast.Dict):
        out: Dict[Any, Any] = {}
        for k, v in zip(node.keys, node.values):
            if k is not None:
                out[_safe_eval(k)] = _safe_eval(v)
        return out
    return None


def parse_netbox_config(source: str) -> Tuple[Dict[str, Any], Dict[str, int], Optional[str]]:
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return {}, {}, f"SyntaxError at line {exc.lineno}: {exc.msg}"

    values: Dict[str, Any] = {}
    lines: Dict[str, int] = {}
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign):
            val = _safe_eval(stmt.value)
            for tgt in stmt.targets:
                if isinstance(tgt, ast.Name):
                    values[tgt.id] = val
                    lines[tgt.id] = stmt.lineno
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name) and stmt.value is not None:
            values[stmt.target.id] = _safe_eval(stmt.value)
            lines[stmt.target.id] = stmt.lineno
    return values, lines, None


def _is_loopback(host: Any) -> bool:
    if isinstance(host, EnvRef) or host is None:
        return True
    h = str(host).strip().lower()
    return h in LOOPBACK_HOSTS or h.startswith("127.") or h.startswith("/")


def audit_config(source: str) -> Dict[str, Any]:
    cfg, lines, parse_err = parse_netbox_config(source)
    findings: List[Finding] = []

    def add(rule_id: str, severity: str, setting: str, msg: str, rem: str) -> None:
        findings.append(
            Finding(
                rule_id=rule_id,
                severity=severity,
                setting=setting,
                message=msg,
                remediation=rem,
                line=lines.get(setting),
            )
        )

    if parse_err:
        add("NBX-000", "CRITICAL", "syntax", parse_err, "Fix Python syntax in configuration.py before deployment.")
        return {"score": 0, "risk_level": "CRITICAL", "finding_count": 1, "findings": [asdict(f) for f in findings]}

    # NBX-001: DEBUG
    if cfg.get("DEBUG") is True or (isinstance(cfg.get("DEBUG"), int) and not isinstance(cfg.get("DEBUG"), bool) and cfg.get("DEBUG") != 0):
        add(
            "NBX-001",
            "CRITICAL",
            "DEBUG",
            "DEBUG = True exposes Django tracebacks, SQL queries, and environment secrets.",
            "Set DEBUG = False in production.",
        )

    # NBX-002: SECRET_KEY
    sk = cfg.get("SECRET_KEY")
    if sk is None:
        add(
            "NBX-002",
            "CRITICAL",
            "SECRET_KEY",
            "SECRET_KEY is missing from configuration.py.",
            "Generate a >=50-character random key via generate_secret_key.py and load via os.environ.get('SECRET_KEY').",
        )
    elif not isinstance(sk, EnvRef):
        s_str = str(sk)
        if len(s_str) < 50 or any(m in s_str.lower() for m in WEAK_SECRET_MARKERS):
            add(
                "NBX-002",
                "CRITICAL",
                "SECRET_KEY",
                "SECRET_KEY is weak (<50 chars), hardcoded, or contains a placeholder token.",
                "Use a >=50-char cryptographically random key injected from environment/secret manager.",
            )

    # NBX-003: ALLOWED_HOSTS
    hosts = cfg.get("ALLOWED_HOSTS")
    if not isinstance(hosts, EnvRef):
        if not hosts or (isinstance(hosts, list) and any(str(h).strip() == "*" for h in hosts)):
            add(
                "NBX-003",
                "CRITICAL",
                "ALLOWED_HOSTS",
                "ALLOWED_HOSTS is empty or contains wildcard '*', enabling HTTP Host header poisoning.",
                "Restrict ALLOWED_HOSTS to explicit NetBox FQDNs (e.g. ['netbox.corp.example']).",
            )

    # NBX-004: DATABASE & REDIS TLS and credentials
    db = cfg.get("DATABASE")
    if isinstance(db, dict):
        pwd = db.get("PASSWORD")
        if isinstance(pwd, str) and pwd:
            add(
                "NBX-004",
                "HIGH",
                "DATABASE",
                "DATABASE['PASSWORD'] is hardcoded in plaintext inside configuration.py.",
                "Load DATABASE['PASSWORD'] from os.environ.get('DB_PASSWORD') or a secret file.",
            )
        host = db.get("HOST", "localhost")
        opts = db.get("OPTIONS") if isinstance(db.get("OPTIONS"), dict) else {}
        sslmode = str(opts.get("sslmode", "")).lower()
        if not _is_loopback(host) and sslmode not in {"require", "verify-ca", "verify-full"}:
            add(
                "NBX-004",
                "HIGH",
                "DATABASE",
                f"Remote PostgreSQL host '{host}' lacks enforced TLS (OPTIONS.sslmode='{sslmode or 'unset'}').",
                "Set DATABASE['OPTIONS'] = {'sslmode': 'verify-full'} (or 'require').",
            )

    redis = cfg.get("REDIS")
    if isinstance(redis, dict):
        for section in ("tasks", "caching"):
            rcfg = redis.get(section)
            if not isinstance(rcfg, dict):
                continue
            rhost = rcfg.get("HOST", "localhost")
            rpwd = rcfg.get("PASSWORD")
            rssl = rcfg.get("SSL", False)
            if not rpwd:
                add(
                    "NBX-004",
                    "HIGH",
                    f"REDIS.{section}",
                    f"REDIS['{section}'] has no PASSWORD configured.",
                    "Configure Redis AUTH/ACL password via environment variable.",
                )
            if not _is_loopback(rhost) and rssl is not True:
                add(
                    "NBX-004",
                    "HIGH",
                    f"REDIS.{section}",
                    f"Remote REDIS['{section}'] host '{rhost}' has SSL disabled.",
                    "Enable 'SSL': True on remote Redis connections.",
                )

    # NBX-005: LOGIN_REQUIRED
    if cfg.get("LOGIN_REQUIRED") is False:
        add(
            "NBX-005",
            "HIGH",
            "LOGIN_REQUIRED",
            "LOGIN_REQUIRED = False exposes internal IPAM, rack, and circuit topology without authentication.",
            "Set LOGIN_REQUIRED = True.",
        )

    # NBX-006: EXEMPT_VIEW_PERMISSIONS
    exempt = cfg.get("EXEMPT_VIEW_PERMISSIONS")
    if isinstance(exempt, list) and any(str(x).strip() == "*" for x in exempt):
        add(
            "NBX-006",
            "HIGH",
            "EXEMPT_VIEW_PERMISSIONS",
            "EXEMPT_VIEW_PERMISSIONS contains '*', bypassing object-level RBAC view checks.",
            "Keep EXEMPT_VIEW_PERMISSIONS = [] and grant granular object permissions.",
        )

    # NBX-007: Cookie & CORS hardening
    if cfg.get("SESSION_COOKIE_SECURE") is False or cfg.get("CSRF_COOKIE_SECURE") is False:
        add(
            "NBX-007",
            "MEDIUM",
            "COOKIE_SECURE",
            "SESSION_COOKIE_SECURE or CSRF_COOKIE_SECURE is explicitly False.",
            "Set both SESSION_COOKIE_SECURE = True and CSRF_COOKIE_SECURE = True behind HTTPS.",
        )
    if cfg.get("CORS_ORIGIN_ALLOW_ALL") is True:
        add(
            "NBX-007",
            "MEDIUM",
            "CORS_ORIGIN_ALLOW_ALL",
            "CORS_ORIGIN_ALLOW_ALL = True allows arbitrary origins to issue cross-origin API requests.",
            "Set CORS_ORIGIN_ALLOW_ALL = False and populate CORS_ORIGIN_WHITELIST explicitly.",
        )

    # NBX-008: Metrics & Remote Auth privilege defaults
    if cfg.get("METRICS_ENABLED") is True:
        add(
            "NBX-008",
            "LOW",
            "METRICS_ENABLED",
            "METRICS_ENABLED = True exposes /metrics Prometheus telemetry; ensure reverse proxy restricts access.",
            "Restrict /metrics at the ingress/reverse proxy to internal Prometheus scrapers.",
        )
    if cfg.get("REMOTE_AUTH_AUTO_CREATE_USER") is True:
        groups = cfg.get("REMOTE_AUTH_DEFAULT_GROUPS") or []
        if isinstance(groups, list) and any("admin" in str(g).lower() or "super" in str(g).lower() for g in groups):
            add(
                "NBX-008",
                "HIGH",
                "REMOTE_AUTH_DEFAULT_GROUPS",
                f"Auto-created remote users are assigned privileged default groups: {groups}.",
                "Assign least-privilege read-only default groups for REMOTE_AUTH_DEFAULT_GROUPS.",
            )

    penalty = sum(SEVERITY_WEIGHTS.get(f.severity, 0) for f in findings)
    score = max(0, 100 - penalty)
    risk = "LOW"
    for sev in ("CRITICAL", "HIGH", "MEDIUM"):
        if any(f.severity == sev for f in findings):
            risk = sev
            break
    return {"score": score, "risk_level": risk, "finding_count": len(findings), "findings": [asdict(f) for f in findings]}


def run_self_test() -> None:
    insecure = """
ALLOWED_HOSTS = ['*']
DEBUG = True
SECRET_KEY = 'changeme-short-key'
LOGIN_REQUIRED = False
EXEMPT_VIEW_PERMISSIONS = ['*']
SESSION_COOKIE_SECURE = False
CORS_ORIGIN_ALLOW_ALL = True
METRICS_ENABLED = True
REMOTE_AUTH_AUTO_CREATE_USER = True
REMOTE_AUTH_DEFAULT_GROUPS = ['NetBox-Admins']
DATABASE = {
    'NAME': 'netbox',
    'USER': 'netbox',
    'PASSWORD': 'PlaintextDbPassword!',
    'HOST': 'pg.internal.corp',
    'PORT': 5432,
}
REDIS = {
    'tasks': {'HOST': 'redis.internal.corp', 'PORT': 6379, 'PASSWORD': '', 'SSL': False},
    'caching': {'HOST': 'redis.internal.corp', 'PORT': 6379, 'PASSWORD': '', 'SSL': False},
}
"""
    r_bad = audit_config(insecure)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    for exp in ("NBX-001", "NBX-002", "NBX-003", "NBX-004", "NBX-005", "NBX-006", "NBX-007", "NBX-008"):
        assert exp in ids, f"Missing {exp}: {ids}"

    hardened = """
import os
ALLOWED_HOSTS = ['netbox.corp.example']
DEBUG = False
SECRET_KEY = os.environ.get('NETBOX_SECRET_KEY')
LOGIN_REQUIRED = True
EXEMPT_VIEW_PERMISSIONS = []
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
CORS_ORIGIN_ALLOW_ALL = False
METRICS_ENABLED = False
DATABASE = {
    'NAME': 'netbox',
    'USER': 'netbox',
    'PASSWORD': os.environ.get('DB_PASSWORD'),
    'HOST': 'pg.internal.corp',
    'OPTIONS': {'sslmode': 'verify-full'},
}
REDIS = {
    'tasks': {'HOST': 'redis.internal.corp', 'PASSWORD': os.environ.get('REDIS_PW'), 'SSL': True},
    'caching': {'HOST': 'redis.internal.corp', 'PASSWORD': os.environ.get('REDIS_PW'), 'SSL': True},
}
"""
    r_good = audit_config(hardened)
    assert r_good["finding_count"] == 0 and r_good["score"] == 100, f"Hardened failed: {r_good}"

    r_syn = audit_config("DEBUG = (\n")
    assert r_syn["findings"][0]["rule_id"] == "NBX-000"

    print(
        f"NETBOX_AUDIT_SELF_TEST PASS | insecure_findings={r_bad['finding_count']} "
        f"| hardened_score={r_good['score']} | syntax_guard=OK"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit NetBox configuration.py safely via Python AST.")
    ap.add_argument("config_file", nargs="?", help="Path to NetBox configuration.py")
    ap.add_argument("--json", action="store_true", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in test suite")
    args = ap.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.config_file:
        ap.error("Provide configuration.py path or --self-test.")

    report = audit_config(Path(args.config_file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"NetBox Security Score: {report['score']}/100 ({report['risk_level']})")
        for f in report["findings"]:
            loc = f" (line {f['line']})" if f["line"] else ""
            print(f"  [{f['severity']}] {f['rule_id']} {f['setting']}{loc}: {f['message']}")
    return 1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in report["findings"]) else 0


if __name__ == "__main__":
    sys.exit(main())
