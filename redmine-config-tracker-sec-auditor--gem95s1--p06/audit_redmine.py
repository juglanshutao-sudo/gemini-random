#!/usr/bin/env python3
"""Offline Redmine configuration.yml / .env Security Auditor (V3)."""
import json
import re
import sys


def _strip_inline_comment(val: str) -> str:
    """Remove unquoted trailing # comments while keeping # inside quoted secrets."""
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


def parse_kv(text: str) -> dict:
    """Parse .env and Redmine YAML, scoping YAML blocks to top-level/default/production."""
    out = {}
    current_section = None
    for raw_line in text.splitlines():
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        stripped = raw_line.strip()
        # Detect top-level YAML environment section headers (e.g. production:, development:, test:, default:)
        sec_m = re.match(r'^([A-Za-z0-9_.-]+)\s*:\s*(#.*)?$', stripped)
        if indent == 0 and sec_m:
            current_section = sec_m.group(1).lower()
            continue
        if current_section in ("development", "test"):
            continue
        m = re.match(r'^(?:export\s+)?([A-Za-z0-9_.-]+)\s*[:=]\s*(.+)$', stripped)
        if m:
            k = m.group(1).strip()
            v = _strip_inline_comment(m.group(2).strip())
            if (len(v) >= 2) and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
                v = v[1:-1]
            out[k] = v
    return out


def audit_redmine(cfg: dict) -> dict:
    findings = []

    def add(rid, sev, title, detail, fix):
        findings.append({"id": rid, "severity": sev, "title": title, "detail": detail, "remediation": fix})

    # RM-001: Weak or missing SECRET_KEY_BASE
    skb = cfg.get("SECRET_KEY_BASE", cfg.get("secret_key_base", ""))
    if not skb or len(skb) < 32 or skb.lower() in ("changeme", "secret", "development", "redmine"):
        add("RM-001", "CRITICAL", "Weak or Missing SECRET_KEY_BASE",
            f"secret_key_base length={len(skb)} enables Rails session cookie forgery.",
            "Generate >= 64 hex chars via `bundle exec rake generate_secret_token`.")
    # RM-002: TLS verification disabled for SMTP
    if str(cfg.get("openssl_verify_mode", "")).lower() == "none":
        add("RM-002", "HIGH", "SMTP TLS Certificate Verification Disabled",
            "openssl_verify_mode: none permits MitM interception of password reset emails.",
            "Set openssl_verify_mode: peer and configure trusted CA bundle.")
    # RM-003: Plaintext SMTP without STARTTLS
    if str(cfg.get("enable_starttls_auto", "true")).lower() == "false" and str(cfg.get("tls", "false")).lower() != "true":
        add("RM-003", "HIGH", "Unencrypted SMTP Delivery",
            "Neither STARTTLS nor implicit TLS is enabled for outgoing email.",
            "Enable enable_starttls_auto: true or tls: true.")
    # RM-004: SCM binary path injection / unrestricted shell
    bad_shell_tokens = (";", "|", "&&", "||", "$(", "`", "\n")
    for k in ("scm_git_command", "scm_subversion_command", "scm_mercurial_command"):
        val = cfg.get(k, "")
        if val and (any(tok in val for tok in bad_shell_tokens) or not val.startswith("/")):
            add("RM-004", "CRITICAL", f"Unsafe SCM Command Path ({k})",
                f"{k}={val!r} is relative or contains shell metacharacters.",
                "Specify an absolute binary path (e.g., /usr/bin/git) without shell operators.")
    # RM-005: Default or short SMTP/DB password
    for k in ("password", "REDMINE_DB_PASSWORD", "smtp_password"):
        val = cfg.get(k, "")
        if val and (len(val) < 12 or val.lower() in ("redmine", "admin", "password", "123456", "root")):
            add("RM-005", "CRITICAL", f"Default/Weak Credential in {k}",
                f"{k} uses a trivial or short (<12 chars) password.",
                "Rotate to a high-entropy secret (>=16 chars) injected via environment/vault.")
    # RM-006: RAILS_ENV not production
    env = cfg.get("RAILS_ENV", "production").lower()
    if env != "production":
        add("RM-006", "HIGH", "Non-Production RAILS_ENV",
            f"RAILS_ENV={env!r} exposes detailed stack traces and disables asset/security hardening.",
            "Set RAILS_ENV=production.")
    # RM-007: Attachment storage under webroot
    att = cfg.get("attachments_storage_path", "")
    if att and ("/public/" in att or att.endswith("/public")):
        add("RM-007", "HIGH", "Attachments Stored Inside Public Webroot",
            f"attachments_storage_path={att!r} allows direct unauthenticated download bypassing Redmine RBAC.",
            "Store attachments outside public/ (e.g., /var/lib/redmine/files).")
    # RM-008: HTTPS enforcement disabled
    if cfg.get("REDMINE_HTTPS", "true").lower() == "false":
        add("RM-008", "MEDIUM", "HTTPS Enforcement Disabled",
            "REDMINE_HTTPS=false allows session cookies over HTTP.",
            "Set REDMINE_HTTPS=true behind TLS reverse proxy.")

    weights = {"CRITICAL": 28, "HIGH": 18, "MEDIUM": 10, "LOW": 4}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}


def self_test():
    bad = """
production:
  SECRET_KEY_BASE=changeme # weak key
  RAILS_ENV=development
  openssl_verify_mode: none # insecure
  enable_starttls_auto: false
  scm_git_command: /usr/bin/git $(id)
  REDMINE_DB_PASSWORD=shortpw
  attachments_storage_path: /srv/redmine/public/uploads
  REDMINE_HTTPS=false
"""
    rb = audit_redmine(parse_kv(bad))
    ids = {f["id"] for f in rb["findings"]}
    assert {"RM-001", "RM-002", "RM-003", "RM-004", "RM-005", "RM-006", "RM-007", "RM-008"}.issubset(ids), ids

    good = """
production:
  SECRET_KEY_BASE: "9a8f7e6d5c4b3a29182736455463728190abcdef1234567890abcdef12345678"
  RAILS_ENV: production # ok
  openssl_verify_mode: peer
  enable_starttls_auto: true
  scm_git_command: /usr/bin/git
  REDMINE_DB_PASSWORD: "xK9#vP2!mQ7@nL4$zR8"
  attachments_storage_path: /var/lib/redmine/files
  REDMINE_HTTPS: true

development:
  openssl_verify_mode: none
  REDMINE_DB_PASSWORD: redmine
"""
    rg = audit_redmine(parse_kv(good))
    assert rg["finding_count"] == 0 and rg["score"] == 100, rg
    print(f"REDMINE AUDITOR SELF-TEST PASS (V3): insecure_findings={rb['finding_count']} (score={rb['score']}), hardened_score={rg['score']}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], "r", encoding="utf-8") as fh:
            print(json.dumps(audit_redmine(parse_kv(fh.read())), indent=2))
    else:
        self_test()
