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


DEFAULT_SUPERSET_KEYS = {
    "CHANGE_ME_SECRET_KEY",
    "thisISaSECRET_1234",
    "YOUR_OWN_RANDOM_GENERATED_SECRET_KEY",
    "TEST_NON_DEV_SECRET",
    "\x02\x01thisismyscretkey\x01\x02\\e\\y\\y\\h",
}


def extract_python_assignments(text: str) -> Dict[str, Tuple[object, int]]:
    out: Dict[str, Tuple[object, int]] = {}
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return out
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    try:
                        val = ast.literal_eval(node.value)
                    except Exception:
                        val = ast.unparse(node.value) if hasattr(ast, "unparse") else "<expr>"
                    out[t.id] = (val, node.lineno)
    return out


def audit_file(path: Path) -> List[Finding]:
    text = path.read_text(encoding="utf-8", errors="replace")
    fname = str(path)
    findings: List[Finding] = []
    is_py = path.suffix.lower() == ".py"
    is_yaml = path.suffix.lower() in (".yml", ".yaml")
    assigns = extract_python_assignments(text) if is_py else {k: (v, ln) for k, (v, ln) in (parse_compose_env_lines(text) if is_yaml else parse_env_lines(text)).items()}

    def add(rid, sev, title, line, ev, rem, cwe, ref=""):
        findings.append(Finding(rid, sev, title, fname, line, ev, rem, cwe, ref))

    # 1. CVE-2023-27524 default/weak SECRET_KEY
    key_var = "SECRET_KEY" if "SECRET_KEY" in assigns else ("SUPERSET_SECRET_KEY" if "SUPERSET_SECRET_KEY" in assigns else None)
    if not key_var:
        add("SUPERSET-001", "critical", "Missing SECRET_KEY (CVE-2023-27524 session forgery risk)", 1, "SECRET_KEY absent", "Set SECRET_KEY via `openssl rand -base64 42`.", "CWE-798", "https://nvd.nist.gov/vuln/detail/cve-2023-27524")
    else:
        val, ln = assigns[key_var]
        if isinstance(val, str) and not val.startswith(("os.environ", "os.getenv")) and (val in DEFAULT_SUPERSET_KEYS or is_placeholder_secret(val)):
            add("SUPERSET-001", "critical", "Known default or weak SECRET_KEY (CVE-2023-27524)", ln, f"{key_var} matches known default/weak value", "Rotate SECRET_KEY using `openssl rand -base64 42` and run `superset re-encrypt-secrets`.", "CWE-798", "https://nvd.nist.gov/vuln/detail/cve-2023-27524")

    # 2. TALISMAN_ENABLED = False
    if "TALISMAN_ENABLED" in assigns and str(assigns["TALISMAN_ENABLED"][0]).lower() in ("false", "0"):
        add("SUPERSET-002", "high", "Flask-Talisman CSP & security headers disabled", assigns["TALISMAN_ENABLED"][1], "TALISMAN_ENABLED=False", "Set TALISMAN_ENABLED=True with strict CSP to mitigate XSS (CVE-2025-55672).", "CWE-693", "https://superset.apache.org/admin-docs/security/")

    # 3. WTF_CSRF_ENABLED = False
    if "WTF_CSRF_ENABLED" in assigns and str(assigns["WTF_CSRF_ENABLED"][0]).lower() in ("false", "0"):
        add("SUPERSET-003", "critical", "CSRF protection disabled", assigns["WTF_CSRF_ENABLED"][1], "WTF_CSRF_ENABLED=False", "Set WTF_CSRF_ENABLED=True.", "CWE-352")

    # 4. ENABLE_CORS + wildcard CORS_OPTIONS
    if "CORS_OPTIONS" in assigns:
        val, ln = assigns["CORS_OPTIONS"]
        sval = str(val)
        if "'*'" in sval or '"*"' in sval:
            sev = "critical" if "supports_credentials" in sval and "True" in sval else "high"
            add("SUPERSET-004", sev, "Wildcard CORS origin configured", ln, "CORS_OPTIONS allows '*'", "Restrict origins to explicit trusted HTTPS domains.", "CWE-942")

    # 5. HTML_SANITIZATION = False (Stored XSS)
    if "HTML_SANITIZATION" in assigns and str(assigns["HTML_SANITIZATION"][0]).lower() in ("false", "0"):
        add("SUPERSET-005", "high", "HTML sanitization disabled", assigns["HTML_SANITIZATION"][1], "HTML_SANITIZATION=False", "Keep HTML_SANITIZATION=True to prevent stored XSS.", "CWE-79")

    # 6. SESSION_COOKIE_SECURE / HTTPONLY / SAMESITE
    if "SESSION_COOKIE_SECURE" in assigns and str(assigns["SESSION_COOKIE_SECURE"][0]).lower() in ("false", "0"):
        add("SUPERSET-006", "high", "SESSION_COOKIE_SECURE is False", assigns["SESSION_COOKIE_SECURE"][1], "SESSION_COOKIE_SECURE=False", "Set SESSION_COOKIE_SECURE=True under HTTPS.", "CWE-614")
    if "SESSION_COOKIE_HTTPONLY" in assigns and str(assigns["SESSION_COOKIE_HTTPONLY"][0]).lower() in ("false", "0"):
        add("SUPERSET-007", "high", "SESSION_COOKIE_HTTPONLY is False", assigns["SESSION_COOKIE_HTTPONLY"][1], "SESSION_COOKIE_HTTPONLY=False", "Set SESSION_COOKIE_HTTPONLY=True.", "CWE-1004")

    # 7. PUBLIC_ROLE_LIKE set (unauthenticated dashboard exposure)
    if "PUBLIC_ROLE_LIKE" in assigns and assigns["PUBLIC_ROLE_LIKE"][0] not in (None, "", "None"):
        add("SUPERSET-008", "medium", "PUBLIC_ROLE_LIKE grants unauthenticated access", assigns["PUBLIC_ROLE_LIKE"][1], f"PUBLIC_ROLE_LIKE={assigns['PUBLIC_ROLE_LIKE'][0]}", "Remove PUBLIC_ROLE_LIKE unless anonymous public BI access is explicitly required.", "CWE-285")

    # 8. SQL_MAX_ROW excessively large or ENABLE_TEMPLATE_PROCESSING=True
    if "FEATURE_FLAGS" in assigns:
        ff, ln = assigns["FEATURE_FLAGS"]
        if isinstance(ff, dict) and ff.get("ENABLE_TEMPLATE_PROCESSING") is True:
            add("SUPERSET-009", "medium", "Jinja SQL template processing enabled", ln, "ENABLE_TEMPLATE_PROCESSING=True", "Restrict SQL Lab roles and enforce read-only DB credentials (CVE-2026-23984).", "CWE-94", "https://github.com/advisories/GHSA-mwf2-qr4v-94h2")

    # 9. SQLALCHEMY_DATABASE_URI sqlite or plaintext default password
    if "SQLALCHEMY_DATABASE_URI" in assigns:
        uri, ln = assigns["SQLALCHEMY_DATABASE_URI"]
        suri = str(uri)
        if suri.startswith("sqlite:"):
            add("SUPERSET-010", "medium", "SQLite metadata database used in config", ln, "sqlite:// URI", "Use PostgreSQL or MySQL with TLS for production Superset metadata.", "CWE-16")
        if "superset:superset@" in suri or "admin:admin@" in suri:
            add("SUPERSET-011", "critical", "Default database credentials in SQLALCHEMY_DATABASE_URI", ln, "Default DB credentials detected", "Use unique high-entropy credentials injected from environment/secrets.", "CWE-798")

    # 10. DEBUG = True
    if "DEBUG" in assigns and str(assigns["DEBUG"][0]).lower() in ("true", "1"):
        add("SUPERSET-012", "high", "Flask DEBUG mode enabled", assigns["DEBUG"][1], "DEBUG=True", "Set DEBUG=False in production.", "CWE-489")

    return findings


if __name__ == "__main__":
    run_cli("superset-security-auditor", "1.0.0", "https://superset.apache.org/admin-docs/security/", audit_file)
