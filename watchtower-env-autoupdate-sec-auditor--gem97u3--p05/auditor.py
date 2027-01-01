#!/usr/bin/env python3
"""Watchtower (.env) Docker Auto-Update Security Auditor."""
import json, re, sys
from pathlib import Path
from urllib.parse import urlparse

WEAK_TOKENS = {"changeme", "secret", "token", "password", "123456", "watchtower", "admin", "test", "default"}

def _parse_env_value(raw: str) -> str:
    v = raw.strip()
    if not v:
        return ""
    if v[0] in ("'", '"'):
        q = v[0]
        end = v.find(q, 1)
        if end != -1:
            return v[1:end]
        return v[1:]
    # Strip whitespace-preceded inline comments on unquoted values
    return re.sub(r"\s+#.*$", "", v).strip()

def parse_env(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if k.startswith("export "):
            k = k[7:].strip()
        env[k] = _parse_env_value(v)
    return env

def is_true(val: str) -> bool:
    return str(val).strip().lower() in ("1", "true", "yes", "on")

def audit_watchtower_env(text: str) -> dict:
    env = parse_env(text)
    findings = []
    def add(rule_id, sev, msg, fix):
        findings.append({"id": rule_id, "severity": sev, "message": msg, "remediation": fix})

    # WT-001/WT-002: Unauthenticated or weak HTTP API token
    api_upd = is_true(env.get("WATCHTOWER_HTTP_API_UPDATE", ""))
    api_met = is_true(env.get("WATCHTOWER_HTTP_API_METRICS", ""))
    token = env.get("WATCHTOWER_HTTP_API_TOKEN", "")
    if api_upd or api_met:
        if not token:
            add("WT-001", "CRITICAL", "HTTP API enabled without WATCHTOWER_HTTP_API_TOKEN (unauthenticated container update/metrics).", "Set a >=32-char cryptographically random WATCHTOWER_HTTP_API_TOKEN.")
        elif len(token) < 24 or token.lower() in WEAK_TOKENS:
            add("WT-002", "HIGH", f"Weak WATCHTOWER_HTTP_API_TOKEN (length={len(token)}).", "Replace with >=32-char random hex/base64 token.")

    # WT-003: Unencrypted remote Docker daemon TCP :2375 (case-insensitive scheme)
    dhost = env.get("DOCKER_HOST", "")
    if dhost.lower().startswith("tcp://") and not is_true(env.get("DOCKER_TLS_VERIFY", "")):
        add("WT-003", "CRITICAL", f"DOCKER_HOST={dhost} uses TCP without DOCKER_TLS_VERIFY=1 (cleartext root-equivalent Docker API).", "Enable DOCKER_TLS_VERIFY=1 with client certs or use a read-restricted socket proxy.")

    # WT-004: Unscoped auto-updates across all containers (exempt monitor-only mode)
    monitor_only = is_true(env.get("WATCHTOWER_MONITOR_ONLY", ""))
    if not monitor_only and not is_true(env.get("WATCHTOWER_LABEL_ENABLE", "")) and not env.get("WATCHTOWER_SCOPE", ""):
        add("WT-004", "HIGH", "Neither WATCHTOWER_LABEL_ENABLE=true nor WATCHTOWER_SCOPE is set; Watchtower auto-updates every container on the host (supply-chain blast radius).", "Set WATCHTOWER_LABEL_ENABLE=true and opt in only vetted containers via com.centurylinklabs.watchtower.enable=true.")

    # WT-005: Aggressive poll interval (< 300s) when WATCHTOWER_SCHEDULE is not overriding it
    poll_raw = env.get("WATCHTOWER_POLL_INTERVAL", "")
    if not env.get("WATCHTOWER_SCHEDULE", "").strip() and poll_raw.isdigit() and int(poll_raw) < 300:
        add("WT-005", "MEDIUM", f"WATCHTOWER_POLL_INTERVAL={poll_raw}s (<300s) risks registry rate-limit exhaustion.", "Use WATCHTOWER_POLL_INTERVAL >= 3600 or a WATCHTOWER_SCHEDULE cron expression.")

    # WT-006/WT-007: Insecure HTTP notification scheme & inline plaintext credentials
    notif = env.get("WATCHTOWER_NOTIFICATION_URL", "")
    if notif:
        urls = [u for u in notif.split() if "://" in u]
        if any(urlparse(u).scheme.lower() == "http" for u in urls):
            add("WT-006", "HIGH", "WATCHTOWER_NOTIFICATION_URL uses cleartext http://.", "Switch notification endpoint to https://.")
        for u in urls:
            m_cred = re.search(r"://([^/\s:@]+):([^/\s@]+)@", u)
            if m_cred and "${" not in m_cred.group(0):
                add("WT-007", "MEDIUM", "WATCHTOWER_NOTIFICATION_URL embeds inline credentials in .env.", "Inject notification URL via Docker secrets / *_FILE or vault.")
                break

    # WT-008: Cleanup disabled (stale vulnerable images accumulate)
    if "WATCHTOWER_CLEANUP" in env and not is_true(env["WATCHTOWER_CLEANUP"]):
        add("WT-008", "LOW", "WATCHTOWER_CLEANUP is explicitly disabled; old vulnerable image layers remain on disk.", "Set WATCHTOWER_CLEANUP=true unless rollback images are managed separately.")

    # WT-009: Debug logging enabled in production
    if is_true(env.get("WATCHTOWER_DEBUG", "")) or is_true(env.get("WATCHTOWER_TRACE", "")):
        add("WT-009", "MEDIUM", "WATCHTOWER_DEBUG/TRACE enabled; verbose logs may expose registry/API headers.", "Disable WATCHTOWER_DEBUG and WATCHTOWER_TRACE in production.")

    weights = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}

def _self_test():
    insecure = """
    WATCHTOWER_HTTP_API_UPDATE=true # enable api
    WATCHTOWER_HTTP_API_TOKEN=secret
    DOCKER_HOST=TCP://10.0.0.5:2375
    WATCHTOWER_POLL_INTERVAL=30
    WATCHTOWER_NOTIFICATION_URL=http://user:pass@notify.local/hook
    WATCHTOWER_DEBUG=true
    WATCHTOWER_CLEANUP=false
    """
    r1 = audit_watchtower_env(insecure)
    ids1 = {f["id"] for f in r1["findings"]}
    assert {"WT-002", "WT-003", "WT-004", "WT-005", "WT-006", "WT-007", "WT-008", "WT-009"}.issubset(ids1), ids1
    assert r1["score"] <= 20

    hardened = """
    WATCHTOWER_LABEL_ENABLE=true # opt-in only
    WATCHTOWER_CLEANUP=true
    WATCHTOWER_SCHEDULE="0 0 4 * * *"
    WATCHTOWER_POLL_INTERVAL=30
    WATCHTOWER_HTTP_API_UPDATE=true
    WATCHTOWER_HTTP_API_TOKEN=9f8a7b6c5d4e3f2a1b0c9d8e7f6a5b4c3d2e1f0a
    DOCKER_HOST=tcp://docker-proxy:2376
    DOCKER_TLS_VERIFY=1
    WATCHTOWER_NOTIFICATION_URL=https://${USER}:${PASS}@hooks.example.com/services/T00/B00/XXX
    """
    r2 = audit_watchtower_env(hardened)
    assert r2["total_findings"] == 0 and r2["score"] == 100, r2

    mon = "WATCHTOWER_MONITOR_ONLY=true\nWATCHTOWER_CLEANUP=true\n"
    assert audit_watchtower_env(mon)["total_findings"] == 0
    print(f"WATCHTOWER_SELFTEST_PASS insecure_score={r1['score']} findings={r1['total_findings']} hardened_score={r2['score']}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        _self_test()
    elif len(sys.argv) > 1:
        print(json.dumps(audit_watchtower_env(Path(sys.argv[1]).read_text(encoding="utf-8")), indent=2, ensure_ascii=False))
    else:
        _self_test()
