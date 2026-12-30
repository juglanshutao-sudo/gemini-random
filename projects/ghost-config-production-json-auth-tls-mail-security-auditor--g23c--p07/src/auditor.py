"""Offline Ghost CMS config.production.json Security Auditor (SARIF 2.1.0)."""
import json
def audit_ghost_config(text: str) -> list[dict]:
    data = json.loads(text)
    findings = []
    url = str(data.get("url", ""))
    if url.lower().startswith("http://") and "localhost" not in url.lower():
        findings.append({"id": "GHOST-TLS-001", "severity": "HIGH", "line": 1, "message": "Ghost url uses plaintext http:// in production."})
    srv = data.get("server") or {}
    if str(srv.get("host", "")) in ("0.0.0.0", "::"):
        findings.append({"id": "GHOST-NET-001", "severity": "MEDIUM", "line": 1, "message": "server.host binds wildcard interface."})
    sec = data.get("security") or {}
    if sec.get("staffDeviceVerification") is False:
        findings.append({"id": "GHOST-AUTH-001", "severity": "HIGH", "line": 1, "message": "security.staffDeviceVerification is disabled."})
    db_pw = str(((data.get("database") or {}).get("connection") or {}).get("password", ""))
    if db_pw and (len(db_pw) < 12 or db_pw.lower() in ("ghost", "root", "password")):
        findings.append({"id": "GHOST-DB-001", "severity": "CRITICAL", "line": 1, "message": "database.connection.password is weak or default."})
    mail_opts = ((data.get("mail") or {}).get("options") or {})
    if mail_opts.get("secure") is False:
        findings.append({"id": "GHOST-MAIL-001", "severity": "MEDIUM", "line": 1, "message": "mail.options.secure is false (unencrypted SMTP)."})
    return findings

def to_sarif(findings: list[dict], uri: str = "config") -> dict:
    sev = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    rules = {f["id"]: {"id": f["id"], "shortDescription": {"text": f["message"]}} for f in findings}
    res = [{"ruleId": f["id"], "level": sev.get(f["severity"], "warning"), "message": {"text": f["message"]},
             "locations": [{"physicalLocation": {"artifactLocation": {"uri": uri}, "region": {"startLine": max(1, int(f.get("line", 1)))}}}]} for f in findings]
    return {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "ghost-auditor", "version": "1.0.0", "rules": list(rules.values())}}, "results": res}]}
