#!/usr/bin/env python3
"""Offline Flowise .env LLM Workflow Security Auditor (V3)."""
import json
import re
import sys


def _strip_inline_comment(val: str) -> str:
    in_quote = None
    for i, ch in enumerate(val):
        if in_quote:
            if ch == in_quote:
                in_quote = None
        else:
            if ch in ("'", '"'):
                in_quote = ch
            elif ch == "#" and (i == 0 or val[i - 1].isspace()):
                return val[:i].strip()
    return val.strip()


def parse_env(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        s = re.sub(r'^export\s+', '', s)
        k, v = s.split("=", 1)
        v = _strip_inline_comment(v.strip())
        if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
            v = v[1:-1]
        out[k.strip()] = v
    return out


def _split_csv(val: str) -> list:
    return [tok.strip() for tok in val.split(",") if tok.strip()]


def audit_flowise(env: dict) -> dict:
    findings = []

    def add(rid, sev, title, detail, fix):
        findings.append({"id": rid, "severity": sev, "title": title, "detail": detail, "remediation": fix})

    # FL-001: Missing Flowise UI basic auth / enterprise auth
    user, pw = env.get("FLOWISE_USERNAME", ""), env.get("FLOWISE_PASSWORD", "")
    if not user or not pw:
        add("FL-001", "CRITICAL", "Unauthenticated Flowise Canvas & API",
            "FLOWISE_USERNAME or FLOWISE_PASSWORD is empty; anyone with network access can edit LLM flows and steal API keys.",
            "Configure FLOWISE_USERNAME + strong FLOWISE_PASSWORD or enable SSO/RBAC.")
    elif len(pw) < 12 or pw.lower() in ("admin", "flowise", "password", "123456"):
        add("FL-001B", "CRITICAL", "Weak FLOWISE_PASSWORD",
            "FLOWISE_PASSWORD is short or uses a default password.",
            "Rotate FLOWISE_PASSWORD to >= 16 random characters.")
    # FL-002: Missing or weak encryption key for stored LLM credentials
    sec_key = env.get("FLOWISE_SECRETKEY_OVERWRITE", "")
    if sec_key and len(sec_key) < 24:
        add("FL-002", "HIGH", "Weak FLOWISE_SECRETKEY_OVERWRITE",
            f"Secret key overwrite length={len(sec_key)} weakens encryption of stored OpenAI/Anthropic credentials.",
            "Use a random >=32-byte secret or let Flowise generate and store key securely.")
    # FL-003: Wildcard CORS origins (handles CSV lists)
    cors_tokens = _split_csv(env.get("CORS_ORIGINS", ""))
    if "*" in cors_tokens:
        add("FL-003", "HIGH", "Wildcard CORS_ORIGINS=*",
            "Any external origin can invoke Flowise prediction endpoints using victim browser credentials.",
            "Restrict CORS_ORIGINS to explicit trusted application domains.")
    # FL-004: Wildcard iframe origins (clickjacking, handles CSV lists)
    iframe_tokens = _split_csv(env.get("IFRAME_ORIGINS", ""))
    if "*" in iframe_tokens:
        add("FL-004", "MEDIUM", "Wildcard IFRAME_ORIGINS=*",
            "Allows arbitrary websites to embed Flowise UI in an iframe (clickjacking).",
            "Restrict IFRAME_ORIGINS to trusted host origins or leave unset.")
    # FL-005: Arbitrary custom function / dangerous Node.js builtin imports
    builtin_tokens = set(_split_csv(env.get("ALLOW_BUILTIN_DEP", "")))
    external_tokens = set(_split_csv(env.get("ALLOW_EXTERNAL_DEP", "")))
    dangerous_builtins = {"*", "child_process", "fs", "vm"}
    if (builtin_tokens & dangerous_builtins) or ("*" in external_tokens):
        add("FL-005", "CRITICAL", "Unrestricted or Dangerous Node.js Dependency Import in Custom Functions",
            f"ALLOW_BUILTIN_DEP={sorted(builtin_tokens)} / ALLOW_EXTERNAL_DEP={sorted(external_tokens)} permits RCE inside JS Function nodes.",
            "Remove wildcards and dangerous builtins (child_process, fs, vm) from allowlists.")
    # FL-006: Verbose debug logging enabled
    if env.get("DEBUG", "false").lower() == "true" or env.get("LOG_LEVEL", "info").lower() == "debug":
        add("FL-006", "MEDIUM", "Verbose Debug Logging Enabled",
            "DEBUG=true or LOG_LEVEL=debug may log prompts, bearer tokens, and LLM tool payloads.",
            "Set DEBUG=false and LOG_LEVEL=info or warn.")
    # FL-007: External DB connection without TLS (postgres, postgresql, mysql, mariadb)
    if env.get("DATABASE_TYPE", "sqlite").lower() in ("postgres", "postgresql", "mysql", "mariadb") and env.get("DATABASE_SSL", "false").lower() != "true":
        add("FL-007", "HIGH", "External Database Connection Without TLS",
            f"DATABASE_TYPE={env.get('DATABASE_TYPE')} has DATABASE_SSL disabled.",
            "Enable DATABASE_SSL=true and verify server certificates.")
    # FL-008: Telemetry enabled
    if env.get("DISABLE_FLOWISE_TELEMETRY", "false").lower() != "true":
        add("FL-008", "LOW", "Telemetry Enabled",
            "DISABLE_FLOWISE_TELEMETRY is not set to true.",
            "Set DISABLE_FLOWISE_TELEMETRY=true for air-gapped or privacy-sensitive deployments.")

    weights = {"CRITICAL": 30, "HIGH": 18, "MEDIUM": 10, "LOW": 4}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}


def self_test():
    bad = """
    export FLOWISE_USERNAME=admin # default
    FLOWISE_PASSWORD=flowise
    FLOWISE_SECRETKEY_OVERWRITE=shortkey
    CORS_ORIGINS=https://a.example.org, *
    IFRAME_ORIGINS=https://b.example.org,*
    ALLOW_BUILTIN_DEP=crypto,child_process
    DEBUG=true
    DATABASE_TYPE=postgresql
    DATABASE_SSL=false
    """
    rb = audit_flowise(parse_env(bad))
    ids = {f["id"] for f in rb["findings"]}
    assert {"FL-001B", "FL-002", "FL-003", "FL-004", "FL-005", "FL-006", "FL-007", "FL-008"}.issubset(ids), ids

    good = """
    export FLOWISE_USERNAME=ops_admin
    FLOWISE_PASSWORD="K9#vM2!pL8@qR4$zT7^wN3"
    FLOWISE_SECRETKEY_OVERWRITE=8f9a7b6c5d4e3f2a1b0c9d8e7f6a5b4c3d2e1f0a
    CORS_ORIGINS=https://app.example.org,https://admin.example.org
    IFRAME_ORIGINS=https://app.example.org
    ALLOW_BUILTIN_DEP=crypto,path
    DEBUG=false
    LOG_LEVEL=warn
    DATABASE_TYPE=mariadb
    DATABASE_SSL=true
    DISABLE_FLOWISE_TELEMETRY=true
    """
    rg = audit_flowise(parse_env(good))
    assert rg["finding_count"] == 0 and rg["score"] == 100, rg
    print(f"FLOWISE AUDITOR SELF-TEST PASS (V3): insecure_findings={rb['finding_count']} (score={rb['score']}), hardened_score={rg['score']}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], "r", encoding="utf-8") as fh:
            print(json.dumps(audit_flowise(parse_env(fh.read())), indent=2))
    else:
        self_test()
