"""Offline Strapi .env Security Auditor (SARIF 2.1.0)."""
import json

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

def audit_strapi_env(text: str) -> list[dict]:
    env = _parse_env(text)
    findings = []
    for key, rid in [("APP_KEYS", "STRAPI-CRYPTO-001"), ("ADMIN_JWT_SECRET", "STRAPI-CRYPTO-002"), ("JWT_SECRET", "STRAPI-CRYPTO-003"), ("API_TOKEN_SALT", "STRAPI-CRYPTO-004")]:
        val, ln = env.get(key, ("", 1))
        if len(val) < 16 or any(p in val.lower() for p in ("tobemodified", "changeme", "secret")):
            findings.append({"id": rid, "severity": "CRITICAL", "line": ln, "message": f"{key} is missing, default placeholder, or < 16 chars."})
    if env.get("DATABASE_SSL", ("true", 1))[0].lower() in ("false", "0"):
        findings.append({"id": "STRAPI-TLS-001", "severity": "HIGH", "line": env["DATABASE_SSL"][1], "message": "DATABASE_SSL is disabled."})
    if env.get("HOST", ("", 1))[0] in ("0.0.0.0", "::"):
        findings.append({"id": "STRAPI-NET-001", "severity": "MEDIUM", "line": env["HOST"][1], "message": "HOST binds wildcard interface."})
    return findings

def to_sarif(findings: list[dict], uri: str = "config") -> dict:
    sev = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    rules = {f["id"]: {"id": f["id"], "shortDescription": {"text": f["message"]}} for f in findings}
    res = [{"ruleId": f["id"], "level": sev.get(f["severity"], "warning"), "message": {"text": f["message"]},
             "locations": [{"physicalLocation": {"artifactLocation": {"uri": uri}, "region": {"startLine": max(1, int(f.get("line", 1)))}}}]} for f in findings]
    return {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "strapi-auditor", "version": "1.0.0", "rules": list(rules.values())}}, "results": res}]}
