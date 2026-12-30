"""Offline Directus .env Security Auditor (SARIF 2.1.0)."""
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

def audit_directus_env(text: str) -> list[dict]:
    env = _parse_env(text)
    findings = []
    sec, ln = env.get("SECRET", ("", 1))
    if len(sec) < 32 or any(p in sec.lower() for p in ("replace-with", "changeme", "secret")):
        findings.append({"id": "DIR-CRYPTO-001", "severity": "CRITICAL", "line": ln, "message": "Directus SECRET is missing, placeholder, or < 32 chars."})
    if env.get("CORS_ENABLED", ("false", 1))[0].lower() == "true":
        orig, ln = env.get("CORS_ORIGIN", ("", 1))
        if orig.lower() in ("true", "*") or "*" in orig:
            findings.append({"id": "DIR-CORS-001", "severity": "HIGH", "line": ln, "message": f"CORS_ORIGIN={orig} reflects or allows all origins."})
    if env.get("REFRESH_TOKEN_COOKIE_SECURE", ("true", 1))[0].lower() == "false":
        findings.append({"id": "DIR-TLS-001", "severity": "HIGH", "line": env["REFRESH_TOKEN_COOKIE_SECURE"][1], "message": "REFRESH_TOKEN_COOKIE_SECURE is false."})
    if env.get("RATE_LIMITER_ENABLED", ("true", 1))[0].lower() == "false":
        findings.append({"id": "DIR-DOS-001", "severity": "MEDIUM", "line": env["RATE_LIMITER_ENABLED"][1], "message": "RATE_LIMITER_ENABLED is false."})
    return findings

def to_sarif(findings: list[dict], uri: str = "config") -> dict:
    sev = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    rules = {f["id"]: {"id": f["id"], "shortDescription": {"text": f["message"]}} for f in findings}
    res = [{"ruleId": f["id"], "level": sev.get(f["severity"], "warning"), "message": {"text": f["message"]},
             "locations": [{"physicalLocation": {"artifactLocation": {"uri": uri}, "region": {"startLine": max(1, int(f.get("line", 1)))}}}]} for f in findings]
    return {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "directus-auditor", "version": "1.0.0", "rules": list(rules.values())}}, "results": res}]}
