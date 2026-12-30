import argparse, json, math, re, sys
from urllib.parse import urlparse

SEV_RANK = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}
SEV_SARIF_LEVEL = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
SEV_SCORE = {"CRITICAL": "9.5", "HIGH": "7.5", "MEDIUM": "5.0", "LOW": "2.5"}
TRUE_VALS = {"true", "1", "yes", "on"}
FALSE_VALS = {"false", "0", "no", "off"}
WEAK_PLACEHOLDERS = {
    "changeme", "change_me", "change-me", "secret", "password", "admin",
    "default", "example", "todo", "test", "postgres", "immich", "paperless",
    "strapi", "directus", "your-secret", "replace-me", "insecure",
}

def _shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())

def is_weak_secret(val: str, min_len: int = 24) -> bool:
    v = val.strip()
    if len(v) < min_len:
        return True
    vl = v.lower()
    if vl in WEAK_PLACEHOLDERS or any(vl.startswith(p) for p in ("changeme", "change_me", "your-", "replace-", "todo")):
        return True
    if len(set(v)) <= 3 or _shannon_entropy(v) < 2.8:
        return True
    return False

def parse_env_text(text: str) -> tuple[dict[str, tuple[str, int]], list[tuple[str, int]]]:
    """Hardened .env parser handling export/tabs, escaped quotes, unquoted # inside passwords, and duplicate keys."""
    env: dict[str, tuple[str, int]] = {}
    dups: list[tuple[str, int]] = []
    for idx, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^export\s+(.+)$", line)
        if m:
            line = m.group(1).strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if v and v[0] in ("\"", "'"):
            q = v[0]
            out = []
            i = 1
            while i < len(v):
                if v[i] == "\\" and i + 1 < len(v):
                    out.append(v[i + 1])
                    i += 2
                    continue
                if v[i] == q:
                    break
                out.append(v[i])
                i += 1
            v = "".join(out)
        else:
            # Strip inline comment only when preceded by whitespace (" #") so passwords with '#' stay intact
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
        if k in env:
            dups.append((k, idx))
        env[k] = (v, idx)
    return env, dups

def is_local_http_url(url: str) -> bool:
    try:
        p = urlparse(url.strip())
        return p.hostname in ("localhost", "127.0.0.1", "::1")
    except Exception:
        return False

def to_sarif(findings: list[dict], tool_name: str, artifact_uri: str, rule_catalog: dict[str, dict] | None = None) -> dict:
    rules_map = {}
    if rule_catalog:
        for rid, meta in rule_catalog.items():
            sev = meta.get("severity", "MEDIUM")
            rules_map[rid] = {
                "id": rid,
                "shortDescription": {"text": meta.get("summary", rid)},
                "defaultConfiguration": {"level": SEV_SARIF_LEVEL.get(sev, "warning")},
                "properties": {"security-severity": SEV_SCORE.get(sev, "5.0")},
            }
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules_map:
            sev = f["severity"]
            rules_map[rid] = {
                "id": rid,
                "shortDescription": {"text": f["message"]},
                "defaultConfiguration": {"level": SEV_SARIF_LEVEL.get(sev, "warning")},
                "properties": {"security-severity": SEV_SCORE.get(sev, "5.0")},
            }
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(rules_map.values())}},
            "results": [{
                "ruleId": f["rule_id"],
                "level": SEV_SARIF_LEVEL.get(f["severity"], "warning"),
                "message": {"text": f["message"]},
                "locations": [{"physicalLocation": {
                    "artifactLocation": {"uri": f.get("file", artifact_uri)},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }}],
            } for f in findings],
        }],
    }

def run_cli(audit_fn, tool_name: str, default_uri: str, rule_catalog: dict[str, dict] | None = None, argv=None) -> int:
    ap = argparse.ArgumentParser(description=f"{tool_name} offline security auditor")
    ap.add_argument("path", help="Path to configuration file to audit")
    ap.add_argument("--format", choices=("json", "sarif"), default="json")
    ap.add_argument("--fail-on", choices=("critical", "high", "medium", "low"), default="high")
    args = ap.parse_args(argv)
    with open(args.path, "r", encoding="utf-8") as fh:
        text = fh.read()
    findings = audit_fn(text, filename=args.path)
    if args.format == "sarif":
        print(json.dumps(to_sarif(findings, tool_name, args.path or default_uri, rule_catalog), indent=2))
    else:
        print(json.dumps(findings, indent=2))
    thresh = SEV_RANK[args.fail_on.upper()]
    return 1 if any(SEV_RANK.get(f["severity"], 0) >= thresh for f in findings) else 0

RULES = {
    "DIR-CRYPTO-001": {"severity": "CRITICAL", "summary": "Missing or weak Directus SECRET or KEY"},
    "DIR-CORS-001": {"severity": "CRITICAL", "summary": "Permissive CORS_ORIGIN reflection (escalated if CORS_CREDENTIALS=true)"},
    "DIR-COOKIE-001": {"severity": "HIGH", "summary": "REFRESH_TOKEN_COOKIE_SECURE or SESSION_COOKIE_SECURE disabled"},
    "DIR-RATE-001": {"severity": "MEDIUM", "summary": "RATE_LIMITER_ENABLED disabled or omitted"},
    "DIR-AUTH-001": {"severity": "CRITICAL", "summary": "Weak bootstrap ADMIN_PASSWORD"},
    "DIR-TLS-001": {"severity": "MEDIUM", "summary": "Plaintext HTTP PUBLIC_URL on non-local host"},
}

def audit_directus_env(text: str, filename: str = ".env") -> list[dict]:
    env, _ = parse_env_text(text)
    findings = []
    for k in ("SECRET", "KEY"):
        val, ln = env.get(k, ("", 1))
        if not val or is_weak_secret(val, min_len=24):
            findings.append({"rule_id": "DIR-CRYPTO-001", "severity": "CRITICAL", "line": ln, "file": filename, "message": f"Directus {k} is missing, weak, or low-entropy."})
    if env.get("CORS_ENABLED", ("false", 1))[0].lower() in TRUE_VALS:
        orig, oln = env.get("CORS_ORIGIN", ("", 1))
        tokens = [t.strip().lower() for t in orig.split(",") if t.strip()]
        if any(t in ("true", "*") for t in tokens):
            creds = env.get("CORS_CREDENTIALS", ("false", 1))[0].lower() in TRUE_VALS
            sev = "CRITICAL" if creds else "HIGH"
            findings.append({"rule_id": "DIR-CORS-001", "severity": sev, "line": oln, "file": filename, "message": "CORS_ORIGIN reflects arbitrary origins (* / true)." + (" Credentialed reflection!" if creds else "")})
    for ck in ("REFRESH_TOKEN_COOKIE_SECURE", "SESSION_COOKIE_SECURE"):
        if ck in env and env[ck][0].lower() in FALSE_VALS:
            findings.append({"rule_id": "DIR-COOKIE-001", "severity": "HIGH", "line": env[ck][1], "file": filename, "message": f"{ck} is disabled."})
    rl_val, rl_ln = env.get("RATE_LIMITER_ENABLED", ("false", 1))
    if rl_val.lower() not in TRUE_VALS:
        findings.append({"rule_id": "DIR-RATE-001", "severity": "MEDIUM", "line": rl_ln, "file": filename, "message": "RATE_LIMITER_ENABLED is disabled or omitted."})
    if "ADMIN_PASSWORD" in env and is_weak_secret(env["ADMIN_PASSWORD"][0], min_len=12):
        findings.append({"rule_id": "DIR-AUTH-001", "severity": "CRITICAL", "line": env["ADMIN_PASSWORD"][1], "file": filename, "message": "Bootstrap ADMIN_PASSWORD is weak."})
    pub, pln = env.get("PUBLIC_URL", ("", 1))
    if pub.lower().startswith("http://") and not is_local_http_url(pub):
        findings.append({"rule_id": "DIR-TLS-001", "severity": "MEDIUM", "line": pln, "file": filename, "message": "PUBLIC_URL uses plaintext HTTP on non-local host."})
    return findings

def main(argv=None) -> int:
    return run_cli(audit_directus_env, "directus-security-auditor", ".env", RULES, argv)

if __name__ == "__main__":
    sys.exit(main())
