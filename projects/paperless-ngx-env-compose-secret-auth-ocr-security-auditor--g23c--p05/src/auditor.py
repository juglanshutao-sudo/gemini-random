"""Offline Paperless-ngx .env Security Auditor (SARIF 2.1.0)."""
import argparse, json, sys

def _strip_comment(val: str) -> str:
    val = val.strip()
    if val.startswith('"') and '"' in val[1:]:
        return val[1:val.index('"', 1)]
    if val.startswith("'") and "'" in val[1:]:
        return val[1:val.index("'", 1)]
    return val.split("#", 1)[0].strip()

def _parse_env(text: str) -> dict[str, tuple[str, int]]:
    out = {}
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = (_strip_comment(v), idx)
    return out

def audit_paperless_env(text: str) -> list[dict]:
    env = _parse_env(text)
    findings = []
    sec, ln = env.get("PAPERLESS_SECRET_KEY", ("", 1))
    if len(sec) < 32 or any(w in sec.lower() for w in ("change-me", "changeme", "secret", "paperless")):
        findings.append({"id": "PLX-CRYPTO-001", "severity": "CRITICAL", "line": ln, "message": "PAPERLESS_SECRET_KEY is missing, default, or < 32 chars."})
    auto_u, ln = env.get("PAPERLESS_AUTO_LOGIN_USERNAME", ("", 1))
    if auto_u:
        findings.append({"id": "PLX-AUTH-001", "severity": "CRITICAL", "line": ln, "message": f"PAPERLESS_AUTO_LOGIN_USERNAME ({auto_u}) bypasses authentication."})
    hosts, ln = env.get("PAPERLESS_ALLOWED_HOSTS", ("", 1))
    if "*" in [h.strip() for h in hosts.split(",")]:
        findings.append({"id": "PLX-NET-001", "severity": "HIGH", "line": ln, "message": "PAPERLESS_ALLOWED_HOSTS contains wildcard '*'."})
    cors, ln = env.get("PAPERLESS_CORS_ALLOWED_HOSTS", ("", 1))
    if "*" in cors:
        findings.append({"id": "PLX-CORS-001", "severity": "HIGH", "line": ln, "message": "PAPERLESS_CORS_ALLOWED_HOSTS contains wildcard '*'."})
    url, ln = env.get("PAPERLESS_URL", ("", 1))
    if url.lower().startswith("http://") and "localhost" not in url.lower() and "127.0.0.1" not in url.lower():
        findings.append({"id": "PLX-TLS-001", "severity": "MEDIUM", "line": ln, "message": "PAPERLESS_URL uses plaintext http://."})
    if env.get("PAPERLESS_DEBUG", ("false", 1))[0].lower() in ("true", "1"):
        findings.append({"id": "PLX-DEBUG-001", "severity": "HIGH", "line": env["PAPERLESS_DEBUG"][1], "message": "PAPERLESS_DEBUG is enabled in production."})
    return findings

def to_sarif(findings: list[dict], uri: str = "config") -> dict:
    sev = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    rules = {f["id"]: {"id": f["id"], "shortDescription": {"text": f["message"]}} for f in findings}
    res = [{"ruleId": f["id"], "level": sev.get(f["severity"], "warning"), "message": {"text": f["message"]},
             "locations": [{"physicalLocation": {"artifactLocation": {"uri": uri}, "region": {"startLine": max(1, int(f.get("line", 1)))}}}]} for f in findings]
    return {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "paperless-ngx-auditor", "version": "1.0.0", "rules": list(rules.values())}}, "results": res}]}
