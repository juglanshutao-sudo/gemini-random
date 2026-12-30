"""Offline Immich .env Security Auditor (SARIF 2.1.0)."""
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

def audit_immich_env(text: str) -> list[dict]:
    env = _parse_env(text)
    findings = []
    dbp, ln = env.get("DB_PASSWORD", ("", 1))
    if len(dbp) < 12 or dbp.lower() in ("postgres", "immich", "changeme", "password"):
        findings.append({"id": "IMM-DB-001", "severity": "CRITICAL", "line": ln, "message": "DB_PASSWORD is missing, default ('postgres'), or < 12 chars."})
    jwt, ln = env.get("JWT_SECRET", ("", 1))
    if jwt and (len(jwt) < 32 or "changeme" in jwt.lower()):
        findings.append({"id": "IMM-CRYPTO-001", "severity": "CRITICAL", "line": ln, "message": "JWT_SECRET is weak or < 32 chars."})
    host, ln = env.get("IMMICH_HOST", ("", 1))
    if host in ("0.0.0.0", "::", "[::]"):
        findings.append({"id": "IMM-NET-001", "severity": "MEDIUM", "line": ln, "message": f"IMMICH_HOST={host} binds all interfaces."})
    if env.get("IMMICH_TRUSTED_PROXIES", ("", 1))[0].strip() in ("*", "0.0.0.0/0"):
        findings.append({"id": "IMM-PROXY-001", "severity": "HIGH", "line": env["IMMICH_TRUSTED_PROXIES"][1], "message": "IMMICH_TRUSTED_PROXIES trusts all IPs."})
    return findings

def to_sarif(findings: list[dict], uri: str = "config") -> dict:
    sev = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    rules = {f["id"]: {"id": f["id"], "shortDescription": {"text": f["message"]}} for f in findings}
    res = [{"ruleId": f["id"], "level": sev.get(f["severity"], "warning"), "message": {"text": f["message"]},
             "locations": [{"physicalLocation": {"artifactLocation": {"uri": uri}, "region": {"startLine": max(1, int(f.get("line", 1)))}}}]} for f in findings]
    return {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "immich-auditor", "version": "1.0.0", "rules": list(rules.values())}}, "results": res}]}
