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
    "PLX-CRYPTO-001": {"severity": "CRITICAL", "summary": "Weak or missing PAPERLESS_SECRET_KEY"},
    "PLX-AUTH-001": {"severity": "CRITICAL", "summary": "Automatic login enabled via PAPERLESS_AUTO_LOGIN_USERNAME"},
    "PLX-AUTH-002": {"severity": "HIGH", "summary": "HTTP Remote-User auth enabled without explicit header/proxy hardening"},
    "PLX-AUTH-003": {"severity": "HIGH", "summary": "Weak PAPERLESS_ADMIN_PASSWORD"},
    "PLX-DEBUG-001": {"severity": "HIGH", "summary": "PAPERLESS_DEBUG enabled in production"},
    "PLX-CORS-001": {"severity": "HIGH", "summary": "Wildcard CORS or ALLOWED_HOSTS exposure"},
    "PLX-TLS-001": {"severity": "MEDIUM", "summary": "Plaintext HTTP PAPERLESS_URL on non-local host"},
    "PLX-OCR-001": {"severity": "MEDIUM", "summary": "Insecure OCR / Tika / Gotenberg external endpoint over plaintext HTTP"},
    "PLX-COMPOSE-001": {"severity": "HIGH", "summary": "Docker Compose exposes privileged mode or public Redis/DB port"},
    "PLX-ENV-DUP": {"severity": "LOW", "summary": "Duplicate key in .env file"},
}

def audit_paperless_compose(text: str, filename: str = "docker-compose.yml") -> list[dict]:
    findings = []
    for idx, line in enumerate(text.splitlines(), start=1):
        s = line.strip()
        if re.match(r"^privileged\s*:\s*true\b", s, re.I):
            findings.append({"rule_id": "PLX-COMPOSE-001", "severity": "HIGH", "line": idx, "file": filename, "message": "Container runs with privileged: true."})
        if re.search(r"['\"]?(?:0\.0\.0\.0:)?(5432|6379|3306):\1['\"]?", s) and "127.0.0.1:" not in s:
            findings.append({"rule_id": "PLX-COMPOSE-001", "severity": "HIGH", "line": idx, "file": filename, "message": "Database or Redis port published publicly without 127.0.0.1 binding."})
    return findings

def audit_paperless_env(text: str, filename: str = ".env") -> list[dict]:
    if "services:" in text and ":" in text and "=" not in text.splitlines()[0]:
        return audit_paperless_compose(text, filename=filename)
    env, dups = parse_env_text(text)
    findings = []
    for k, ln in dups:
        findings.append({"rule_id": "PLX-ENV-DUP", "severity": "LOW", "line": ln, "file": filename, "message": f"Duplicate .env key '{k}' overrides earlier value."})
    sk, ln = env.get("PAPERLESS_SECRET_KEY", ("", 1))
    if not sk or is_weak_secret(sk, min_len=32):
        findings.append({"rule_id": "PLX-CRYPTO-001", "severity": "CRITICAL", "line": ln, "file": filename, "message": "PAPERLESS_SECRET_KEY is missing, weak, or low-entropy."})
    if "PAPERLESS_AUTO_LOGIN_USERNAME" in env and env["PAPERLESS_AUTO_LOGIN_USERNAME"][0]:
        findings.append({"rule_id": "PLX-AUTH-001", "severity": "CRITICAL", "line": env["PAPERLESS_AUTO_LOGIN_USERNAME"][1], "file": filename, "message": "PAPERLESS_AUTO_LOGIN_USERNAME bypasses authentication."})
    ru, rln = env.get("PAPERLESS_ENABLE_HTTP_REMOTE_USER", ("", 1))
    if ru.lower() in TRUE_VALS and not env.get("PAPERLESS_HTTP_REMOTE_USER_HEADER_NAME", ("", 1))[0]:
        findings.append({"rule_id": "PLX-AUTH-002", "severity": "HIGH", "line": rln, "file": filename, "message": "PAPERLESS_ENABLE_HTTP_REMOTE_USER enabled without explicit header name hardening."})
    if "PAPERLESS_ADMIN_PASSWORD" in env and is_weak_secret(env["PAPERLESS_ADMIN_PASSWORD"][0], min_len=12):
        findings.append({"rule_id": "PLX-AUTH-003", "severity": "HIGH", "line": env["PAPERLESS_ADMIN_PASSWORD"][1], "file": filename, "message": "PAPERLESS_ADMIN_PASSWORD is weak or default."})
    dbg, dln = env.get("PAPERLESS_DEBUG", ("false", 1))
    if dbg.lower() in TRUE_VALS:
        findings.append({"rule_id": "PLX-DEBUG-001", "severity": "HIGH", "line": dln, "file": filename, "message": "PAPERLESS_DEBUG is enabled."})
    for k in ("PAPERLESS_ALLOWED_HOSTS", "PAPERLESS_CORS_ALLOWED_HOSTS"):
        val, vln = env.get(k, ("", 1))
        tokens = [t.strip() for t in val.split(",") if t.strip()]
        if "*" in tokens:
            findings.append({"rule_id": "PLX-CORS-001", "severity": "HIGH", "line": vln, "file": filename, "message": f"{k} contains wildcard '*'."})
    url, uln = env.get("PAPERLESS_URL", ("", 1))
    if url.lower().startswith("http://") and not is_local_http_url(url):
        findings.append({"rule_id": "PLX-TLS-001", "severity": "MEDIUM", "line": uln, "file": filename, "message": "PAPERLESS_URL uses plaintext HTTP on a non-local host."})
    for k in ("PAPERLESS_TIKA_ENDPOINT", "PAPERLESS_TIKA_GOTENBERG_ENDPOINT"):
        ep, eln = env.get(k, ("", 1))
        if ep.lower().startswith("http://") and not is_local_http_url(ep) and not re.match(r"^http://[a-z0-9_-]+(:\d+)?$", ep, re.I):
            findings.append({"rule_id": "PLX-OCR-001", "severity": "MEDIUM", "line": eln, "file": filename, "message": f"{k} connects to external OCR service over plaintext HTTP."})
    return findings

def main(argv=None) -> int:
    return run_cli(audit_paperless_env, "paperless-ngx-auditor", ".env", RULES, argv)

if __name__ == "__main__":
    sys.exit(main())
