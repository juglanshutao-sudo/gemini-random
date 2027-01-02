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

    # 1. SECRET_KEY weak/missing
    if "SECRET_KEY" not in env:
        add("OUTLINE-001", "critical", "Missing SECRET_KEY", 1, "SECRET_KEY not set", "Generate 32-byte hex key via `openssl rand -hex 32`.", "CWE-798")
    else:
        val, ln = env["SECRET_KEY"]
        if is_placeholder_secret(val) or len(val) < 32:
            add("OUTLINE-001", "critical", "Weak or placeholder SECRET_KEY", ln, f"SECRET_KEY length={len(val)}", "Replace with 64-char hex from `openssl rand -hex 32`.", "CWE-798")

    # 2. UTILS_SECRET weak/missing
    if "UTILS_SECRET" not in env:
        add("OUTLINE-002", "high", "Missing UTILS_SECRET", 1, "UTILS_SECRET not set", "Set UTILS_SECRET to a unique 32-byte random hex value.", "CWE-798")
    else:
        val, ln = env["UTILS_SECRET"]
        if is_placeholder_secret(val) or len(val) < 32:
            add("OUTLINE-002", "high", "Weak or placeholder UTILS_SECRET", ln, f"UTILS_SECRET length={len(val)}", "Generate distinct 64-char hex UTILS_SECRET.", "CWE-798")

    # 3. SECRET_KEY == UTILS_SECRET reuse
    if "SECRET_KEY" in env and "UTILS_SECRET" in env and env["SECRET_KEY"][0] == env["UTILS_SECRET"][0]:
        add("OUTLINE-003", "high", "SECRET_KEY and UTILS_SECRET reuse the same value", env["UTILS_SECRET"][1], "Key reuse detected", "Use cryptographically independent values for SECRET_KEY and UTILS_SECRET.", "CWE-321")

    # 4. FILE_STORAGE=local (CVE-2025-58351 same-domain attachment CSP/XSS risk)
    if "FILE_STORAGE" in env and env["FILE_STORAGE"][0].lower() == "local":
        add("OUTLINE-004", "high", "Local file storage enabled (same-origin attachment XSS/CSP risk)", env["FILE_STORAGE"][1], "FILE_STORAGE=local", "Use isolated S3/MinIO bucket on a separate domain (FILE_STORAGE=s3) and upgrade >=0.84.0 (CVE-2025-58351).", "CWE-79", "https://nvd.nist.gov/vuln/detail/CVE-2025-58351")

    # 5. NODE_TLS_REJECT_UNAUTHORIZED=0
    if "NODE_TLS_REJECT_UNAUTHORIZED" in env and env["NODE_TLS_REJECT_UNAUTHORIZED"][0] == "0":
        add("OUTLINE-005", "critical", "TLS certificate verification globally disabled", env["NODE_TLS_REJECT_UNAUTHORIZED"][1], "NODE_TLS_REJECT_UNAUTHORIZED=0", "Remove NODE_TLS_REJECT_UNAUTHORIZED=0 and trust internal CAs via NODE_EXTRA_CA_CERTS.", "CWE-295", "https://docs.getoutline.com/s/hosting/doc/self-signed-certificates-IcLsCLsjje")

    # 6. FORCE_HTTPS=false
    if "FORCE_HTTPS" in env and env["FORCE_HTTPS"][0].lower() in ("false", "0", "no"):
        add("OUTLINE-006", "high", "HTTPS enforcement disabled", env["FORCE_HTTPS"][1], f"FORCE_HTTPS={env['FORCE_HTTPS'][0]}", "Set FORCE_HTTPS=true behind TLS-terminating reverse proxy.", "CWE-319")

    # 7. Plaintext HTTP URL or OIDC_ISSUER_URL
    for key in ("URL", "OIDC_ISSUER_URL", "AWS_S3_UPLOAD_BUCKET_URL"):
        if key in env and is_non_loopback_http_url(env[key][0]):
            add("OUTLINE-007", "high", f"Plaintext HTTP endpoint in {key}", env[key][1], f"{key}={env[key][0]}", f"Use https:// for {key} in production.", "CWE-319")

    # 8. PGSSLMODE=disable
    if "PGSSLMODE" in env and env["PGSSLMODE"][0].lower() == "disable":
        add("OUTLINE-008", "medium", "PostgreSQL TLS disabled", env["PGSSLMODE"][1], "PGSSLMODE=disable", "Use PGSSLMODE=require or verify-full when connecting over network.", "CWE-319")

    # 9. S3 public-read ACL
    if "AWS_S3_ACL" in env and "public" in env["AWS_S3_ACL"][0].lower():
        add("OUTLINE-009", "high", "Public S3 ACL exposes uploaded attachments", env["AWS_S3_ACL"][1], f"AWS_S3_ACL={env['AWS_S3_ACL'][0]}", "Set AWS_S3_ACL=private and serve via signed URLs.", "CWE-732")

    # 10. OIDC client secret weak
    if "OIDC_CLIENT_SECRET" in env and is_placeholder_secret(env["OIDC_CLIENT_SECRET"][0]):
        add("OUTLINE-010", "high", "Weak or placeholder OIDC_CLIENT_SECRET", env["OIDC_CLIENT_SECRET"][1], "Low-entropy OIDC_CLIENT_SECRET", "Rotate OIDC_CLIENT_SECRET in your IdP and inject via secrets manager.", "CWE-798")

    # 11. Compose unpinned :latest image tag or 0.0.0.0 Redis/Postgres exposure
    if is_yaml:
        for idx, raw in enumerate(text.splitlines(), start=1):
            if re.search(r"image:\s*docker\.getoutline\.com/outlinewiki/outline:latest\b", raw):
                add("OUTLINE-011", "medium", "Unpinned Outline Docker image tag (:latest)", idx, raw.strip(), "Pin an explicit release tag (e.g., >=1.7.1) per Outline Docker hosting docs.", "CWE-1104", "https://docs.getoutline.com/s/hosting/doc/docker-7pfeLP5a8t")
            if re.search(r"(?:0\.0\.0\.0:|\[::\]:|\b)(?:\d+:)?(5432|6379)\b", raw) and "127.0.0.1:" not in raw and "[::1]:" not in raw and ":" in raw:
                add("OUTLINE-012", "high", "PostgreSQL or Redis port published publicly", idx, raw.strip(), "Keep Postgres/Redis on an internal Docker network without host port publishing.", "CWE-668")

    return findings


if __name__ == "__main__":
    run_cli("outline-security-auditor", "1.0.0", "https://docs.getoutline.com/s/hosting/doc/docker-7pfeLP5a8t", audit_file)
