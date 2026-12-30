import argparse, ast, base64, json, math, os, re, sys
from urllib.parse import urlparse
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple


SEVERITY_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}
SARIF_LEVEL = {"low": "note", "medium": "warning", "high": "error", "critical": "error"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    file: str
    line: int
    evidence: str
    remediation: str
    cwe: str = ""
    reference: str = ""


def is_loopback_http_url(url: str) -> bool:
    parsed = urlparse(url.strip())
    return parsed.scheme.lower() == "http" and (parsed.hostname or "").lower() in ("localhost", "127.0.0.1", "::1")

def is_non_loopback_http_url(url: str) -> bool:
    parsed = urlparse(url.strip())
    return parsed.scheme.lower() == "http" and (parsed.hostname or "").lower() not in ("localhost", "127.0.0.1", "::1", "")


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())


def parse_env_lines(text: str) -> Dict[str, Tuple[str, int]]:
    out: Dict[str, Tuple[str, int]] = {}
    for idx, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        # Strip inline comment when unquoted
        if v and v[0] not in ("'", '"') and " #" in v:
            v = v.split(" #", 1)[0].strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            v = v[1:-1]
        out[k] = (v, idx)
    return out


def parse_compose_env_lines(text: str) -> Dict[str, Tuple[str, int]]:
    out: Dict[str, Tuple[str, int]] = {}
    for idx, raw in enumerate(text.splitlines(), start=1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        # Match "- KEY=VAL" or "KEY: VAL"
        m1 = re.match(r"^-\s+([A-Za-z0-9_]+)\s*=\s*(.*)$", s)
        m2 = re.match(r"^([A-Za-z0-9_]+)\s*:\s*(.*)$", s)
        m = m1 or m2
        if m:
            k, v = m.group(1), m.group(2).strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
                v = v[1:-1]
            out[k] = (v, idx)
    return out


def is_placeholder_secret(val: str) -> bool:
    low = val.strip().lower()
    bad_tokens = [
        "changeme", "change_me", "replace_me", "your_secret", "example",
        "secret", "password", "test", "default", "insecure", "dummy", "123456",
        "abcdef", "generate_a_unique", "this_is_not_secret", "change_this",
    ]
    if not low or len(low) < 16:
        return True
    if any(t in low for t in bad_tokens):
        return True
    return shannon_entropy(val) < 3.0


def to_sarif(tool_name: str, tool_version: str, info_uri: str, findings: List[Finding]) -> dict:
    rules_map = {}
    results = []
    for f in findings:
        if f.rule_id not in rules_map:
            rules_map[f.rule_id] = {
                "id": f.rule_id,
                "name": f.title,
                "shortDescription": {"text": f.title},
                "help": {"text": f.remediation},
                "defaultConfiguration": {"level": SARIF_LEVEL.get(f.severity, "warning")},
                "helpUri": f.reference or info_uri,
                "properties": {"security-severity": str({"low": 3.0, "medium": 5.5, "high": 8.0, "critical": 9.5}.get(f.severity, 5.5)), "tags": ["security"] + ([f"external/cwe/{f.cwe.lower()}"] if f.cwe else [])},
            }
        results.append({
            "ruleId": f.rule_id,
            "level": SARIF_LEVEL.get(f.severity, "warning"),
            "message": {"text": f"{f.title}: {f.evidence} — Remediation: {f.remediation}"},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": Path(f.file).as_posix()},
                    "region": {"startLine": max(1, int(f.line))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {
                "driver": {
                    "name": tool_name,
                    "version": tool_version,
                    "informationUri": info_uri,
                    "rules": list(rules_map.values()),
                }
            },
            "results": results,
        }],
    }


def format_text(findings: List[Finding]) -> str:
    if not findings:
        return "PASS: No security misconfigurations detected."
    lines = []
    for f in findings:
        lines.append(f"[{f.severity.upper()}] {f.rule_id} {f.file}:{f.line} — {f.title} ({f.evidence})")
        lines.append(f"  Fix: {f.remediation}")
    return "\n".join(lines)


def run_cli(tool_name: str, tool_version: str, info_uri: str, audit_fn):
    ap = argparse.ArgumentParser(description=f"{tool_name} offline static configuration security auditor")
    ap.add_argument("paths", nargs="+", help="Config files or directories to audit")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    ap.add_argument("--fail-on", choices=["none", "low", "medium", "high", "critical"], default="high")
    ap.add_argument("--out", default="", help="Optional output file path")
    args = ap.parse_args()

    findings: List[Finding] = []
    for p_str in args.paths:
        p = Path(p_str)
        if p.is_dir():
            skip_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv"}
            allow_exts = {".env", ".yml", ".yaml", ".py", ".conf", ".ini"}
            for child in sorted(p.rglob("*")):
                if not child.is_file():
                    continue
                if any(part in skip_dirs for part in child.parts):
                    continue
                low_name = child.name.lower()
                if low_name.endswith((".example", ".sample", ".template", ".dist")):
                    continue
                if low_name.startswith(".env") or child.suffix.lower() in allow_exts:
                    findings.extend(audit_fn(child))
        elif p.is_file():
            findings.extend(audit_fn(p))

    if args.format == "sarif":
        payload = json.dumps(to_sarif(tool_name, tool_version, info_uri, findings), indent=2)
    elif args.format == "json":
        payload = json.dumps({"tool": tool_name, "count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2)
    else:
        payload = format_text(findings)

    if args.out:
        Path(args.out).write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)

    if args.fail_on != "none":
        thresh = SEVERITY_ORDER[args.fail_on]
        if any(SEVERITY_ORDER.get(f.severity, 0) >= thresh for f in findings):
            sys.exit(2)


def audit_file(path: Path) -> List[Finding]:
    text = path.read_text(encoding="utf-8", errors="replace")
    fname = str(path)
    is_yaml = path.suffix.lower() in (".yml", ".yaml")
    env = parse_compose_env_lines(text) if is_yaml else parse_env_lines(text)
    findings: List[Finding] = []

    def add(rid, sev, title, line, ev, rem, cwe, ref=""):
        findings.append(Finding(rid, sev, title, fname, line, ev, rem, cwe, ref))

    # 1. MONGO_URL without authentication credentials
    if "MONGO_URL" in env:
        uri, ln = env["MONGO_URL"]
        parsed_mongo = urlparse(uri)
        if parsed_mongo.scheme.lower() == "mongodb" and not parsed_mongo.username:
            add("RC-001", "critical", "Unauthenticated MongoDB connection string (MONGO_URL)", ln, "No credentials in MONGO_URL", "Enable MongoDB auth and include credentials + authSource=admin in MONGO_URL.", "CWE-306", "https://docs.rocket.chat/docs/configure-external-mongodb-for-rocket-chat")
        if "tls=false" in uri.lower() or "ssl=false" in uri.lower():
            add("RC-002", "high", "MongoDB TLS explicitly disabled in MONGO_URL", ln, "tls=false/ssl=false", "Enable tls=true for external MongoDB connections.", "CWE-319")

    # 2. ROOT_URL plaintext http://
    if "ROOT_URL" in env:
        url, ln = env["ROOT_URL"]
        if is_non_loopback_http_url(url):
            add("RC-003", "high", "Plaintext HTTP ROOT_URL", ln, f"ROOT_URL={url}", "Serve Rocket.Chat over HTTPS and set ROOT_URL=https://...", "CWE-319", "https://docs.rocket.chat/docs/deploy-with-docker-docker-compose")

    # 3. OVERWRITE_SETTING_API_Enable_CORS / CORSOrigin wildcard
    if "OVERWRITE_SETTING_API_CORS_Origin" in env and env["OVERWRITE_SETTING_API_CORS_Origin"][0].strip() == "*":
        add("RC-004", "high", "Wildcard API CORS origin (*)", env["OVERWRITE_SETTING_API_CORS_Origin"][1], "API_CORS_Origin=*", "Restrict API_CORS_Origin to explicit trusted origins.", "CWE-942")

    # 4. Accounts_TwoFactorAuthentication_Enabled disabled
    if "OVERWRITE_SETTING_Accounts_TwoFactorAuthentication_Enabled" in env and env["OVERWRITE_SETTING_Accounts_TwoFactorAuthentication_Enabled"][0].lower() in ("false", "0"):
        add("RC-005", "high", "Two-factor authentication globally disabled", env["OVERWRITE_SETTING_Accounts_TwoFactorAuthentication_Enabled"][1], "2FA disabled", "Enable 2FA and keep Rocket.Chat patched (CVE-2026-30831).", "CWE-308", "https://github.com/RocketChat/Rocket.Chat/security/advisories/GHSA-7qr6-q62g-hm63")

    # 5. Weak ADMIN_PASS
    if "ADMIN_PASS" in env and is_placeholder_secret(env["ADMIN_PASS"][0]):
        add("RC-006", "critical", "Weak or placeholder ADMIN_PASS", env["ADMIN_PASS"][1], "Low-entropy ADMIN_PASS", "Use a strong generated admin password and remove ADMIN_PASS after initial bootstrap.", "CWE-798")

    # 6. NODE_TLS_REJECT_UNAUTHORIZED=0
    if "NODE_TLS_REJECT_UNAUTHORIZED" in env and env["NODE_TLS_REJECT_UNAUTHORIZED"][0] == "0":
        add("RC-007", "critical", "TLS certificate validation disabled", env["NODE_TLS_REJECT_UNAUTHORIZED"][1], "NODE_TLS_REJECT_UNAUTHORIZED=0", "Remove NODE_TLS_REJECT_UNAUTHORIZED=0 and configure trusted CAs.", "CWE-295")

    # 7. API_Enable_Rate_Limiter disabled
    if "OVERWRITE_SETTING_API_Enable_Rate_Limiter" in env and env["OVERWRITE_SETTING_API_Enable_Rate_Limiter"][0].lower() in ("false", "0"):
        add("RC-008", "high", "API rate limiter disabled", env["OVERWRITE_SETTING_API_Enable_Rate_Limiter"][1], "API_Enable_Rate_Limiter=false", "Keep API rate limiting enabled.", "CWE-307")

    # 8. Compose checks: exposed MongoDB 27017, unpinned rocketchat:latest, insecure BIND_IP
    if is_yaml:
        for idx, raw in enumerate(text.splitlines(), start=1):
            if re.search(r"[\"']?(0\.0\.0\.0:)?27017:27017[\"']?", raw):
                add("RC-009", "critical", "MongoDB port 27017 published on host", idx, raw.strip(), "Do not expose 27017 publicly; keep MongoDB on an isolated internal Docker network.", "CWE-668")
            if re.search(r"image:\s*registry\.rocket\.chat/rocketchat/rocket\.chat:latest\b", raw):
                add("RC-010", "medium", "Unpinned Rocket.Chat Docker image (:latest)", idx, raw.strip(), "Pin a patched release (>=8.0.0 / >=7.13.3 for CVE-2026-28514).", "CWE-1104", "https://github.com/RocketChat/Rocket.Chat/security/advisories/GHSA-w6vw-mrgv-69vf")
            if re.search(r"MONGODB_BIND_IP\s*[:=]\s*0\.0\.0\.0", raw):
                add("RC-011", "high", "MongoDB bound to 0.0.0.0", idx, raw.strip(), "Bind MongoDB to loopback or private interface only.", "CWE-668")

    return findings


if __name__ == "__main__":
    run_cli("rocketchat-security-auditor", "1.0.0", "https://docs.rocket.chat/docs/deploy-with-docker-docker-compose", audit_file)
