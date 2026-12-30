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
    "GH-PARSE-001": {"severity": "CRITICAL", "summary": "Invalid or malformed JSON configuration"},
    "GH-TLS-001": {"severity": "HIGH", "summary": "Plaintext HTTP public or admin URL"},
    "GH-NET-001": {"severity": "HIGH", "summary": "Ghost server binds to 0.0.0.0 instead of 127.0.0.1"},
    "GH-AUTH-001": {"severity": "HIGH", "summary": "Brute-force spam protection disabled"},
    "GH-DB-001": {"severity": "CRITICAL", "summary": "Weak or plaintext default database password / SSL disabled"},
    "GH-MAIL-001": {"severity": "MEDIUM", "summary": "Insecure SMTP TLS settings (rejectUnauthorized=false or plaintext port)"},
}

def _find_line(text: str, key: str) -> int:
    pat = re.compile(rf'"{re.escape(key)}"\s*:')
    for idx, line in enumerate(text.splitlines(), start=1):
        if pat.search(line):
            return idx
    return 1

def audit_ghost_config(text: str, filename: str = "config.production.json") -> list[dict]:
    try:
        cfg = json.loads(text)
    except json.JSONDecodeError as e:
        return [{"rule_id": "GH-PARSE-001", "severity": "CRITICAL", "line": e.lineno, "file": filename, "message": f"Malformed JSON: {e.msg}"}]
    if not isinstance(cfg, dict):
        return [{"rule_id": "GH-PARSE-001", "severity": "CRITICAL", "line": 1, "file": filename, "message": "Root JSON value must be an object."}]
    findings = []
    for key_name, val in [("url", cfg.get("url", "")), ("admin.url", (cfg.get("admin") or {}).get("url", "") if isinstance(cfg.get("admin"), dict) else "")]:
        if isinstance(val, str) and val.lower().startswith("http://") and not is_local_http_url(val):
            findings.append({"rule_id": "GH-TLS-001", "severity": "HIGH", "line": _find_line(text, "url"), "file": filename, "message": f"Ghost {key_name} uses plaintext HTTP on non-local host."})
    srv = cfg.get("server")
    if isinstance(srv, dict) and str(srv.get("host", "")) in ("0.0.0.0", "::"):
        findings.append({"rule_id": "GH-NET-001", "severity": "HIGH", "line": _find_line(text, "host"), "file": filename, "message": "Ghost server binds directly to 0.0.0.0/:: instead of 127.0.0.1."})
    spam = cfg.get("spam")
    if spam is False or (isinstance(spam, str) and spam.lower() in FALSE_VALS):
        findings.append({"rule_id": "GH-AUTH-001", "severity": "HIGH", "line": _find_line(text, "spam"), "file": filename, "message": "Brute-force spam protection is disabled."})
    db = cfg.get("database")
    if isinstance(db, dict) and isinstance(db.get("connection"), dict):
        conn = db["connection"]
        pw = str(conn.get("password", ""))
        if pw and is_weak_secret(pw, min_len=12):
            findings.append({"rule_id": "GH-DB-001", "severity": "CRITICAL", "line": _find_line(text, "password"), "file": filename, "message": "Ghost database password is weak or default."})
        if conn.get("ssl") is False:
            findings.append({"rule_id": "GH-DB-001", "severity": "HIGH", "line": _find_line(text, "ssl"), "file": filename, "message": "Ghost database SSL is explicitly disabled."})
    mail = cfg.get("mail")
    if isinstance(mail, dict) and isinstance(mail.get("options"), dict):
        mopt = mail["options"]
        tls = mopt.get("tls")
        if isinstance(tls, dict) and tls.get("rejectUnauthorized") is False:
            findings.append({"rule_id": "GH-MAIL-001", "severity": "HIGH", "line": _find_line(text, "rejectUnauthorized"), "file": filename, "message": "SMTP TLS certificate verification disabled (rejectUnauthorized: false)."})
        # Do not FP on port 587 STARTTLS when requireTLS is True
        if mopt.get("secure") is False and not (mopt.get("port") == 587 and mopt.get("requireTLS") is True):
            findings.append({"rule_id": "GH-MAIL-001", "severity": "MEDIUM", "line": _find_line(text, "secure"), "file": filename, "message": "SMTP mail.options.secure is false without port 587 requireTLS."})
    return findings

def main(argv=None) -> int:
    return run_cli(audit_ghost_config, "ghost-config-auditor", "config.production.json", RULES, argv)

if __name__ == "__main__":
    sys.exit(main())
