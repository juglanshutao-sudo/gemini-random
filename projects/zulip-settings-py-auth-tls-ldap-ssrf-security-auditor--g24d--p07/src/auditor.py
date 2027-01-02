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
    assigns = extract_python_assignments(text)
    findings: List[Finding] = []

    def add(rid, sev, title, line, ev, rem, cwe, ref=""):
        findings.append(Finding(rid, sev, title, fname, line, ev, rem, cwe, ref))

    # 1. DEBUG = True
    if "DEBUG" in assigns and assigns["DEBUG"][0] is True:
        add("ZULIP-001", "critical", "DEBUG enabled in Zulip settings.py", assigns["DEBUG"][1], "DEBUG = True", "Set DEBUG = False in production.", "CWE-489")

    # 2. Hardcoded secrets in settings.py instead of /etc/zulip/zulip-secrets.conf
    for secret_key in ("SECRET_KEY", "AUTH_LDAP_BIND_PASSWORD", "EMAIL_HOST_PASSWORD", "CAMO_KEY"):
        if secret_key in assigns and isinstance(assigns[secret_key][0], str) and len(assigns[secret_key][0]) > 0 and not assigns[secret_key][0].startswith(("get_secret(", "os.environ", "os.getenv")):
            add("ZULIP-002", "critical", f"Hardcoded {secret_key} in settings.py", assigns[secret_key][1], f"{secret_key} stored in settings.py", "Move credentials to /etc/zulip/zulip-secrets.conf and load via get_secret().", "CWE-798", "https://zulip.readthedocs.io/en/latest/production/authentication-methods.html")

    # 3. Unencrypted LDAP URI
    if "AUTH_LDAP_SERVER_URI" in assigns:
        uri, ln = assigns["AUTH_LDAP_SERVER_URI"]
        if isinstance(uri, str) and uri.lower().startswith("ldap://"):
            start_tls = assigns.get("AUTH_LDAP_START_TLS", (False, 0))[0]
            if start_tls is not True:
                add("ZULIP-003", "high", "Unencrypted ldap:// without AUTH_LDAP_START_TLS", ln, f"AUTH_LDAP_SERVER_URI={uri}", "Use ldaps:// or enable AUTH_LDAP_START_TLS = True.", "CWE-319")

    # 4. LDAP TLS certificate validation disabled
    if "OPT_X_TLS_NEVER" in text:
        for idx, line in enumerate(text.splitlines(), start=1):
            if "OPT_X_TLS_NEVER" in line and not line.strip().startswith("#"):
                add("ZULIP-004", "critical", "LDAP TLS certificate verification disabled (OPT_X_TLS_NEVER)", idx, line.strip(), "Use ldap.OPT_X_TLS_DEMAND with a valid CA bundle.", "CWE-295")

    # 5. REMOTE_POSTGRES_SSLMODE = disable
    if "REMOTE_POSTGRES_SSLMODE" in assigns and str(assigns["REMOTE_POSTGRES_SSLMODE"][0]).lower() == "disable":
        add("ZULIP-005", "high", "Remote PostgreSQL TLS disabled", assigns["REMOTE_POSTGRES_SSLMODE"][1], "REMOTE_POSTGRES_SSLMODE='disable'", "Set REMOTE_POSTGRES_SSLMODE='verify-full' or 'require'.", "CWE-319", "https://zulip.readthedocs.io/en/latest/production/postgresql.html")

    # 6. CAMO_URI disabled (direct external image hotlinking / IP leak)
    if "CAMO_URI" in assigns and assigns["CAMO_URI"][0] in ("", None):
        add("ZULIP-006", "medium", "Camo image proxy disabled", assigns["CAMO_URI"][1], "CAMO_URI is empty", "Keep Camo enabled ('/external_content/') to prevent client IP leaks and SSRF.", "CWE-918", "https://zulip.readthedocs.io/en/stable/production/securing-your-zulip-server.html")

    # 7. EXTERNAL_HOST / ALLOWED_HOSTS wildcard
    if "ALLOWED_HOSTS" in assigns:
        ah, ln = assigns["ALLOWED_HOSTS"]
        if isinstance(ah, (list, tuple)) and "*" in ah:
            add("ZULIP-007", "high", "Wildcard ALLOWED_HOSTS", ln, "ALLOWED_HOSTS contains '*'", "Restrict ALLOWED_HOSTS to your exact Zulip domain(s).", "CWE-20")

    # 8. DevAuthBackend enabled in production
    if "AUTHENTICATION_BACKENDS" in assigns:
        backends, ln = assigns["AUTHENTICATION_BACKENDS"]
        if "DevAuthBackend" in str(backends):
            add("ZULIP-008", "critical", "DevAuthBackend enabled in production settings", ln, "DevAuthBackend in AUTHENTICATION_BACKENDS", "Remove DevAuthBackend immediately; use Email/LDAP/SAML/OIDC backends.", "CWE-287")

    # 9. Outgoing HTTP proxy / Smokescreen disabled or bypassed
    if "S3_SKIP_PROXY" in assigns and assigns["S3_SKIP_PROXY"][0] is True:
        add("ZULIP-009", "low", "S3_SKIP_PROXY enabled (verify private network isolation)", assigns["S3_SKIP_PROXY"][1], "S3_SKIP_PROXY=True", "Ensure S3 endpoint is trusted and Smokescreen remains enforced for user-supplied URLs.", "CWE-918")

    # 10. RATE_LIMITING = False
    if "RATE_LIMITING" in assigns and assigns["RATE_LIMITING"][0] is False:
        add("ZULIP-010", "high", "Rate limiting disabled", assigns["RATE_LIMITING"][1], "RATE_LIMITING=False", "Keep RATE_LIMITING=True to defend against credential stuffing and API enumeration (CVE-2024-56136).", "CWE-307", "https://nvd.nist.gov/vuln/detail/CVE-2024-56136")

    return findings


if __name__ == "__main__":
    run_cli("zulip-security-auditor", "1.0.0", "https://zulip.readthedocs.io/en/stable/production/securing-your-zulip-server.html", audit_file)
