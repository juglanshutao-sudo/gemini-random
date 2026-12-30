"""Offline Metabase .env / .properties Security Auditor V2 (H2, JDBC ssl=false, SARIF 2.1.0)."""
import argparse, json, re, sys

def _strip_comment(val: str) -> str:
    val = val.strip()
    if val.startswith('"') and '"' in val[1:]:
        return val[1:val.index('"', 1)]
    if val.startswith("'") and "'" in val[1:]:
        return val[1:val.index("'", 1)]
    return val.split("#", 1)[0].strip()

def _parse_kv(text: str) -> dict[str, tuple[str, int]]:
    out = {}
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        m = re.match(r"^([A-Za-z0-9_.-]+)\s*[:=]\s*(.*)$", line)
        if m:
            out[m.group(1).strip()] = (_strip_comment(m.group(2)), idx)
    return out

def audit_metabase_config(text: str) -> list[dict]:
    env = _parse_kv(text)
    findings = []
    enc, ln = env.get("MB_ENCRYPTION_SECRET_KEY", ("", 1))
    if len(enc) < 16 or enc.lower() in ("changeme", "secret"):
        findings.append({"id": "MB-CRYPTO-001", "severity": "CRITICAL", "line": ln, "message": "MB_ENCRYPTION_SECRET_KEY is missing, weak, or < 16 chars."})
    db_type, ln = env.get("MB_DB_TYPE", ("", 1))
    if db_type.lower() == "h2":
        findings.append({"id": "MB-DB-002", "severity": "HIGH", "line": ln, "message": "MB_DB_TYPE=h2 uses embedded H2 DB (unsafe for production)."})
    host, ln = env.get("MB_JETTY_HOST", ("", 1))
    ssl = env.get("MB_JETTY_SSL", ("false", 1))[0].lower()
    if host in ("0.0.0.0", "::", "[::]") and ssl not in ("true", "1"):
        findings.append({"id": "MB-TLS-001", "severity": "HIGH", "line": ln, "message": f"MB_JETTY_HOST={host} binds wildcard without MB_JETTY_SSL=true."})
    uri, ln = env.get("MB_DB_CONNECTION_URI", ("", 1))
    if "sslmode=disable" in uri.lower() or "ssl=false" in uri.lower():
        findings.append({"id": "MB-DB-001", "severity": "HIGH", "line": ln, "message": "MB_DB_CONNECTION_URI explicitly disables TLS (sslmode=disable or ssl=false)."})
    if env.get("MB_ENABLE_PUBLIC_SHARING", ("false", 1))[0].lower() == "true":
        findings.append({"id": "MB-AUTH-001", "severity": "MEDIUM", "line": env["MB_ENABLE_PUBLIC_SHARING"][1], "message": "MB_ENABLE_PUBLIC_SHARING is enabled."})
    if env.get("MB_PASSWORD_COMPLEXITY", ("normal", 1))[0].lower() == "weak":
        findings.append({"id": "MB-AUTH-002", "severity": "MEDIUM", "line": env["MB_PASSWORD_COMPLEXITY"][1], "message": "MB_PASSWORD_COMPLEXITY is set to weak."})
    return findings

def to_sarif(findings: list[dict], uri: str = "config") -> dict:
    sev_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    rules = {}
    results = []
    for f in findings:
        rid = f["id"]
        if rid not in rules:
            rules[rid] = {"id": rid, "shortDescription": {"text": f["message"]}}
        results.append({
            "ruleId": rid,
            "level": sev_map.get(f["severity"], "warning"),
            "message": {"text": f["message"]},
            "locations": [{"physicalLocation": {"artifactLocation": {"uri": uri}, "region": {"startLine": max(1, int(f.get("line", 1)))}}}]
        })
    return {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "metabase-auditor", "version": "2.0.0", "rules": list(rules.values())}}, "results": results}]}

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    args = ap.parse_args()
    try:
        findings = audit_metabase_config(open(args.path, encoding="utf-8").read())
    except OSError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(to_sarif(findings, args.path) if args.format == "sarif" else findings, indent=2))

if __name__ == "__main__":
    main()
