#!/usr/bin/env python3
"""Woodpecker CI Self-Hosted .env Security Auditor (v1.0).

Audits self-hosted Woodpecker CI server/agent .env configurations for
WOODPECKER_AGENT_SECRET entropy, WOODPECKER_OPEN registration exposure,
WOODPECKER_HOST HTTPS, WOODPECKER_ADMIN pinning, webhook/OAuth secrets,
and database/gRPC transport security posture.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List
from urllib.parse import unquote, urlparse

WEAK = {
    "", "secret", "changeme", "password", "woodpecker", "admin", "default",
    "123456", "supersecret", "mysecret", "replace_me",
}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


def parse_env_text(text: str) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if re.match(r"^export\s+", line):
            line = re.sub(r"^export\s+", "", line, count=1).strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if v and v[0] in ("'", '"'):
            q = v[0]
            end = v.find(q, 1)
            if end != -1:
                v = v[1:end]
        else:
            if " #" in v:
                v = v.split(" #", 1)[0].strip()
            elif "\t#" in v:
                v = v.split("\t#", 1)[0].strip()
        env[k] = v
    return env


def _is_weak(val: str, min_len: int = 32) -> bool:
    s = val.strip()
    return s.lower() in WEAK or len(s) < min_len or len(set(s)) < 8


def _is_loopback(host: str) -> bool:
    return (host or "").lower().strip("[]") in {"localhost", "127.0.0.1", "::1"}


def audit_env(env: Dict[str, str]) -> List[Finding]:
    findings: List[Finding] = []

    # 1. WOODPECKER_AGENT_SECRET
    agent_sec = env.get("WOODPECKER_AGENT_SECRET", "")
    if _is_weak(agent_sec, 32):
        findings.append(Finding(
            "WP-AGENT-SECRET", "CRITICAL", "WOODPECKER_AGENT_SECRET",
            "WOODPECKER_AGENT_SECRET is missing, weak, or shorter than 32 characters.",
            "Generate a 32+ byte random secret: openssl rand -hex 32.",
        ))

    # 2. WOODPECKER_HOST HTTPS
    host_url = env.get("WOODPECKER_HOST", "")
    if host_url:
        p = urlparse(host_url)
        if p.scheme != "https" and not _is_loopback(p.hostname or ""):
            findings.append(Finding(
                "WP-HTTP-HOST", "HIGH", "WOODPECKER_HOST",
                f"WOODPECKER_HOST uses insecure scheme: {host_url}.",
                "Configure WOODPECKER_HOST with https:// behind TLS termination.",
            ))

    # 3. Open registration without org/repo allowlist
    if env.get("WOODPECKER_OPEN", "false").lower() == "true":
        orgs = env.get("WOODPECKER_ORGS", "").strip()
        repos = env.get("WOODPECKER_REPO_OWNERS", "").strip()
        wild_org = any(t.strip() == "*" for t in orgs.split(",") if t.strip())
        wild_repo = any(t.strip() == "*" for t in repos.split(",") if t.strip())
        if (not orgs and not repos) or wild_org or wild_repo:
            findings.append(Finding(
                "WP-OPEN-UNSCOPED", "CRITICAL", "WOODPECKER_OPEN",
                "WOODPECKER_OPEN=true without WOODPECKER_ORGS or WOODPECKER_REPO_OWNERS allows any forge user to register and run pipelines.",
                "Set WOODPECKER_OPEN=false or restrict WOODPECKER_ORGS / WOODPECKER_REPO_OWNERS.",
            ))

    # 4. Admin pinning
    if not env.get("WOODPECKER_ADMIN", "").strip():
        findings.append(Finding(
            "WP-ADMIN-UNSET", "MEDIUM", "WOODPECKER_ADMIN",
            "WOODPECKER_ADMIN is unset; admin accounts are not explicitly pinned.",
            "Set WOODPECKER_ADMIN to specific trusted forge usernames.",
        ))

    # 5. Privileged plugins wildcard
    priv = env.get("WOODPECKER_PLUGINS_PRIVILEGED", "")
    if any(tok.strip() == "*" or ":*" in tok or tok.strip().endswith("/*") for tok in priv.split(",") if tok.strip()):
        findings.append(Finding(
            "WP-PRIV-WILDCARD", "CRITICAL", "WOODPECKER_PLUGINS_PRIVILEGED",
            f"Overly permissive wildcard in WOODPECKER_PLUGINS_PRIVILEGED={priv}.",
            "Pin exact image repositories/tags in WOODPECKER_PLUGINS_PRIVILEGED.",
        ))

    # 6. gRPC transport security for remote agents
    grpc_addr = env.get("WOODPECKER_SERVER", "").strip()
    grpc_host = urlparse(f"grpc://{grpc_addr}").hostname or "" if grpc_addr else ""
    if grpc_host and not _is_loopback(grpc_host) and grpc_host.lower() not in {"woodpecker-server"}:
        if env.get("WOODPECKER_GRPC_SECURE", "").lower() != "true":
            findings.append(Finding(
                "WP-GRPC-INSECURE", "HIGH", "WOODPECKER_GRPC_SECURE",
                f"Remote agent connects to {grpc_addr} without WOODPECKER_GRPC_SECURE=true.",
                "Enable WOODPECKER_GRPC_SECURE=true (TLS) for remote agent gRPC links.",
            ))

    # 7. Database datasource (skip SQLite file paths)
    db_driver = env.get("WOODPECKER_DATABASE_DRIVER", "sqlite3").lower()
    db_ds = env.get("WOODPECKER_DATABASE_DATASOURCE", "")
    if db_driver in {"postgres", "mysql"} and db_ds:
        if db_driver == "mysql" and "://" not in db_ds and "@" in db_ds:
            creds = db_ds.split("@", 1)[0]
            pw = creds.split(":", 1)[1] if ":" in creds else ""
        else:
            p = urlparse(db_ds)
            pw = unquote(p.password or "")
        if _is_weak(pw, 16):
            findings.append(Finding(
                "WP-DB-PASS", "HIGH", "WOODPECKER_DATABASE_DATASOURCE",
                f"{db_driver} datasource password is missing or weaker than 16 characters.",
                "Use a strong 16+ char database password and enforce TLS (sslmode=require).",
            ))
        if db_driver == "postgres" and "sslmode=disable" in db_ds.lower():
            findings.append(Finding(
                "WP-DB-SSL-OFF", "HIGH", "WOODPECKER_DATABASE_DATASOURCE",
                "PostgreSQL datasource explicitly disables SSL (sslmode=disable).",
                "Use sslmode=require or verify-full for PostgreSQL connections.",
            ))

    # 8. Forge OAuth secret check (if configured)
    for k in ("WOODPECKER_GITHUB_SECRET", "WOODPECKER_GITLAB_SECRET", "WOODPECKER_GITEA_SECRET", "WOODPECKER_FORGEJO_SECRET"):
        if k in env and _is_weak(env[k], 16):
            findings.append(Finding(
                f"WP-OAUTH-{k}", "HIGH", k,
                f"{k} is empty or appears to be a weak placeholder.",
                f"Populate {k} with the real OAuth client secret from your forge.",
            ))

    return findings


def run_self_test() -> None:
    insecure = """
    export WOODPECKER_AGENT_SECRET=supersecret # weak
    WOODPECKER_HOST=http://ci.corp.example.com
    WOODPECKER_OPEN=true
    WOODPECKER_PLUGINS_PRIVILEGED=plugins/*
    WOODPECKER_SERVER=ci.corp.example.com:9000
    WOODPECKER_GRPC_SECURE=false
    WOODPECKER_DATABASE_DRIVER=postgres
    WOODPECKER_DATABASE_DATASOURCE=postgres://wp:weak@pg.corp.example:5432/wp?sslmode=disable
    WOODPECKER_GITHUB_SECRET=changeme
    """
    f_bad = audit_env(parse_env_text(insecure))
    ids = {f.rule_id for f in f_bad}
    for req in ("WP-AGENT-SECRET", "WP-HTTP-HOST", "WP-OPEN-UNSCOPED", "WP-ADMIN-UNSET",
                "WP-PRIV-WILDCARD", "WP-GRPC-INSECURE", "WP-DB-PASS", "WP-DB-SSL-OFF",
                "WP-OAUTH-WOODPECKER_GITHUB_SECRET"):
        assert req in ids, f"Missing {req}; got {ids}"

    hardened = """
    export WOODPECKER_AGENT_SECRET="a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90" # prod
    WOODPECKER_HOST=https://ci.corp.example.com
    WOODPECKER_OPEN=false
    WOODPECKER_ADMIN=secops_admin
    WOODPECKER_PLUGINS_PRIVILEGED=woodpeckerci/plugin-docker-buildx:4.1.0
    WOODPECKER_DATABASE_DRIVER=sqlite3
    WOODPECKER_DATABASE_DATASOURCE=/var/lib/woodpecker/woodpecker.sqlite
    WOODPECKER_GITHUB_SECRET=gh_OAuth_9kL2mN5pQ8rT1vW4xZ7b
    """
    f_ok = audit_env(parse_env_text(hardened))
    assert len(f_ok) == 0, f"Expected 0 findings on hardened config, got {f_ok}"
    print(f"SELF-TEST PASS: insecure_findings={len(f_bad)}, hardened_findings={len(f_ok)}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Woodpecker CI self-hosted .env security auditor")
    ap.add_argument("env_file", nargs="?", help="Path to .env file")
    ap.add_argument("--json", action="store_true", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in test suite")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.env_file:
        ap.error("Provide an env_file or --self-test")
    env = parse_env_text(Path(args.env_file).read_text(encoding="utf-8"))
    findings = audit_env(env)
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message} -> {f.remediation}")
        print(f"Total findings: {len(findings)}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
