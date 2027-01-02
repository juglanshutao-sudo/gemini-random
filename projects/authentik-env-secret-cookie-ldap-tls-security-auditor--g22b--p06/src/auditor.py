"""Offline Authentik .env Security Auditor V2 (comment/export hardened, entropy check, SARIF 2.1.0)."""
import argparse, json, re, sys

def _strip_comment(val: str) -> str:
    val = val.strip()
    if (val.startswith('"') and '"' in val[1:]):
        return val[1:val.index('"', 1)]
    if (val.startswith("'") and "'" in val[1:]):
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

def _is_weak_secret(val: str) -> bool:
    if len(val) < 32:
        return True
    low = val.lower()
    if any(p in low for p in ("changeme", "secret", "authentik", "password")):
        return True
    return len(set(val)) < 8

def audit_authentik_env(text: str) -> list[dict]:
    env = _parse_env(text)
    findings = []
    sec, ln = env.get("AUTHENTIK_SECRET_KEY", ("", 1))
    if _is_weak_secret(sec):
        findings.append({"id": "AK-CRYPTO-001", "severity": "CRITICAL", "line": ln, "message": "AUTHENTIK_SECRET_KEY is missing, weak, low-entropy, or < 32 chars."})
    dbg, ln = env.get("AUTHENTIK_DEBUG", ("false", 1))
    if dbg.lower() in ("true", "1", "yes"):
        findings.append({"id": "AK-DEBUG-001", "severity": "HIGH", "line": ln, "message": "AUTHENTIK_DEBUG is enabled in production."})
    dbp, ln = env.get("AUTHENTIK_POSTGRESQL__PASSWORD", ("", 1))
    if dbp and (len(dbp) < 12 or dbp.lower() in ("postgres", "authentik", "password")):
        findings.append({"id": "AK-DB-001", "severity": "HIGH", "line": ln, "message": "AUTHENTIK_POSTGRESQL__PASSWORD is weak or default."})
    ssl, ln = env.get("AUTHENTIK_POSTGRESQL__SSLMODE", ("", 1))
    if ssl.lower() in ("disable", "allow", "prefer"):
        findings.append({"id": "AK-TLS-001", "severity": "MEDIUM", "line": ln, "message": f"AUTHENTIK_POSTGRESQL__SSLMODE is {ssl} (downgradeable or disabled)."})
    host, ln = env.get("AUTHENTIK_LISTEN__HTTP", ("", 1))
    if re.match(r"^(0\.0\.0\.0|\[::\]|::)?:\d+$", host) or host.startswith("0.0.0.0") or host.startswith("[::]"):
        findings.append({"id": "AK-NET-001", "severity": "MEDIUM", "line": ln, "message": f"AUTHENTIK_LISTEN__HTTP ({host}) binds wildcard interface."})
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
    return {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "authentik-auditor", "version": "2.0.0", "rules": list(rules.values())}}, "results": results}]}

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    args = ap.parse_args()
    try:
        findings = audit_authentik_env(open(args.path, encoding="utf-8").read())
    except OSError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(to_sarif(findings, args.path) if args.format == "sarif" else findings, indent=2))

if __name__ == "__main__":
    main()
