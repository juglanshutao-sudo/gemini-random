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

    # 1. APP_KEY missing or default/weak
    if "APP_KEY" not in env:
        add("BOOKSTACK-001", "critical", "Missing APP_KEY", 1, "APP_KEY absent", "Run `php artisan key:generate` to create a 32-byte base64 APP_KEY.", "CWE-798")
    else:
        val, ln = env["APP_KEY"]
        raw = val[7:] if val.startswith("base64:") else val
        bad_b64 = False
        if val.startswith("base64:"):
            try:
                bad_b64 = len(base64.b64decode(raw, validate=True)) != 32
            except Exception:
                bad_b64 = True
        if bad_b64 or is_placeholder_secret(raw) or "somerandomstring" in val.lower():
            add("BOOKSTACK-001", "critical", "Default or weak APP_KEY", ln, "Weak/default APP_KEY", "Generate a fresh key via `php artisan key:generate`.", "CWE-798", "https://www.bookstackapp.com/docs/admin/updates/")

    # 2. APP_DEBUG=true
    if "APP_DEBUG" in env and env["APP_DEBUG"][0].lower() in ("true", "1"):
        add("BOOKSTACK-002", "critical", "APP_DEBUG enabled in production", env["APP_DEBUG"][1], "APP_DEBUG=true", "Set APP_DEBUG=false to prevent stack-trace & secret disclosure.", "CWE-209")

    # 3. ALLOW_UNTRUSTED_SERVER_FETCHING=true (SSRF risk, CVE-2023-6199 / PDF rendering)
    if "ALLOW_UNTRUSTED_SERVER_FETCHING" in env and env["ALLOW_UNTRUSTED_SERVER_FETCHING"][0].lower() in ("true", "1"):
        add("BOOKSTACK-003", "high", "ALLOW_UNTRUSTED_SERVER_FETCHING enabled (SSRF risk)", env["ALLOW_UNTRUSTED_SERVER_FETCHING"][1], "ALLOW_UNTRUSTED_SERVER_FETCHING=true", "Disable ALLOW_UNTRUSTED_SERVER_FETCHING unless strictly required and isolate egress (CVE-2023-6199).", "CWE-918", "https://www.bookstackapp.com/docs/admin/security/")

    # 4. ALLOW_CONTENT_SCRIPTS=true (XSS risk)
    if "ALLOW_CONTENT_SCRIPTS" in env and env["ALLOW_CONTENT_SCRIPTS"][0].lower() in ("true", "1"):
        add("BOOKSTACK-004", "critical", "ALLOW_CONTENT_SCRIPTS enabled (Stored XSS risk)", env["ALLOW_CONTENT_SCRIPTS"][1], "ALLOW_CONTENT_SCRIPTS=true", "Remove ALLOW_CONTENT_SCRIPTS and enforce APP_CONTENT_FILTERING=js,form,iframe.", "CWE-79")

    # 5. APP_CONTENT_FILTERING disabled/empty
    if "APP_CONTENT_FILTERING" in env and "js" not in {tok.strip().lower() for tok in env["APP_CONTENT_FILTERING"][0].split(",") if tok.strip()}:
        add("BOOKSTACK-005", "high", "APP_CONTENT_FILTERING disabled", env["APP_CONTENT_FILTERING"][1], f"APP_CONTENT_FILTERING={env['APP_CONTENT_FILTERING'][0]}", "Enable default HTML filtering (APP_CONTENT_FILTERING=js,form,iframe).", "CWE-79")

    # 6. Plaintext HTTP APP_URL
    if "APP_URL" in env and is_non_loopback_http_url(env["APP_URL"][0]):
        add("BOOKSTACK-006", "high", "Plaintext HTTP APP_URL", env["APP_URL"][1], f"APP_URL={env['APP_URL'][0]}", "Use https:// for APP_URL.", "CWE-319")

    # 7. SESSION_SECURE_COOKIE=false
    if "SESSION_SECURE_COOKIE" in env and env["SESSION_SECURE_COOKIE"][0].lower() in ("false", "0"):
        add("BOOKSTACK-007", "high", "SESSION_SECURE_COOKIE disabled", env["SESSION_SECURE_COOKIE"][1], "SESSION_SECURE_COOKIE=false", "Set SESSION_SECURE_COOKIE=true when serving over HTTPS.", "CWE-614")

    # 8. EXPORT_PDF_COMMAND / ALLOW_ROBOTS / wkhtmltopdf
    if "ALLOW_WKHTMLTOPDF" in env and env["ALLOW_WKHTMLTOPDF"][0].lower() in ("true", "1"):
        add("BOOKSTACK-008", "high", "Deprecated wkhtmltopdf enabled", env["ALLOW_WKHTMLTOPDF"][1], "ALLOW_WKHTMLTOPDF=true", "Migrate to dompdf or hardened Chromium PDF command (wkhtmltopdf deprecated in v24.05).", "CWE-918", "https://www.bookstackapp.com/docs/admin/pdf-rendering/")

    # 9. Weak DB_PASS
    if "DB_PASS" in env and is_placeholder_secret(env["DB_PASS"][0]):
        add("BOOKSTACK-009", "high", "Weak or placeholder DB_PASS", env["DB_PASS"][1], "Low-entropy DB_PASS", "Use a strong generated database password.", "CWE-798")

    # 10. LDAP_TLS_INSECURE=true
    if "LDAP_TLS_INSECURE" in env and env["LDAP_TLS_INSECURE"][0].lower() in ("true", "1"):
        add("BOOKSTACK-010", "critical", "LDAP TLS certificate verification disabled", env["LDAP_TLS_INSECURE"][1], "LDAP_TLS_INSECURE=true", "Set LDAP_TLS_INSECURE=false and trust your LDAP CA.", "CWE-295")

    return findings


if __name__ == "__main__":
    run_cli("bookstack-security-auditor", "1.0.0", "https://www.bookstackapp.com/docs/admin/security/", audit_file)
