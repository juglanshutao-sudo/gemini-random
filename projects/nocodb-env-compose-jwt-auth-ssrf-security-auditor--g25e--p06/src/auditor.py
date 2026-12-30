import argparse, base64, json, math, os, re, sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.parse import urlparse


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


def is_non_loopback_http(url: str) -> bool:
    p = urlparse(url.strip())
    return p.scheme.lower() == "http" and (p.hostname or "").lower() not in ("localhost", "127.0.0.1", "::1", "")


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())


def is_placeholder_secret(val: str) -> bool:
    s = val.strip()
    if s.startswith("${") and s.endswith("}") and ":-" not in s:
        return False  # external env substitution reference
    if s.startswith("${") and ":-" in s and s.endswith("}"):
        s = s.split(":-", 1)[1][:-1].strip()
    low = s.lower()
    if not low or len(low) < 16:
        return True
    bad = ("changeme", "change_me", "replace_me", "your_secret", "example", "password", "insecure", "dummy", "123456", "this_is_not_secret")
    if any(b in low for b in bad):
        return True
    return shannon_entropy(s) < 3.0


def parse_env_or_compose(path: Path) -> Tuple[Dict[str, Tuple[str, int]], bool, str]:
    text = path.read_text(encoding="utf-8", errors="replace")
    is_yaml = path.suffix.lower() in (".yml", ".yaml")
    out: Dict[str, Tuple[str, int]] = {}
    for idx, raw in enumerate(text.splitlines(), start=1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if is_yaml:
            m = re.match(r"^-\s+[\"']?([A-Za-z0-9_]+)\s*=\s*(.*?)[\"']?$", s) or re.match(r"^([A-Za-z0-9_]+)\s*:\s*(.*)$", s)
            if not m:
                continue
            k, v = m.group(1), m.group(2).strip()
        else:
            s = re.sub(r"^export\s+", "", s)
            if "=" not in s:
                continue
            k, v = s.split("=", 1)
            k, v = k.strip(), v.strip()
        if v and v[0] not in ("'", '"') and " #" in v:
            v = v.split(" #", 1)[0].strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            v = v[1:-1]
        out[k] = (v, idx)
    return out, is_yaml, text


def to_sarif(tool_name: str, tool_version: str, info_uri: str, findings: List[Finding]) -> dict:
    rules_map = {}
    results = []
    for f in findings:
        if f.rule_id not in rules_map:
            rules_map[f.rule_id] = {
                "id": f.rule_id,
                "name": f.rule_id.replace("-", "_"),
                "shortDescription": {"text": f.title},
                "help": {"text": f.remediation},
                "helpUri": f.reference or info_uri,
                "defaultConfiguration": {"level": SARIF_LEVEL.get(f.severity, "warning")},
                "properties": {
                    "security-severity": str({"low": 3.0, "medium": 5.5, "high": 8.0, "critical": 9.5}.get(f.severity, 5.5)),
                    "tags": ["security"] + ([f"external/cwe/{f.cwe.lower()}"] if f.cwe else []),
                },
            }
        results.append({
            "ruleId": f.rule_id,
            "level": SARIF_LEVEL.get(f.severity, "warning"),
            "message": {"text": f"{f.title}: {f.evidence} — Fix: {f.remediation}"},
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
            "tool": {"driver": {"name": tool_name, "version": tool_version, "informationUri": info_uri, "rules": list(rules_map.values())}},
            "results": results,
        }],
    }


def run_cli(tool_name: str, tool_version: str, info_uri: str, audit_fn):
    ap = argparse.ArgumentParser(description=f"{tool_name} offline static configuration security auditor")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    ap.add_argument("--fail-on", choices=["none", "low", "medium", "high", "critical"], default="high")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    skip_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv"}
    allow_exts = {".env", ".yml", ".yaml"}
    findings: List[Finding] = []
    for p_str in args.paths:
        p = Path(p_str)
        if p.is_dir():
            for child in sorted(p.rglob("*")):
                if not child.is_file() or any(pt in skip_dirs for pt in child.parts):
                    continue
                low = child.name.lower()
                if low.endswith((".example", ".sample", ".template", ".dist")):
                    continue
                if low.startswith(".env") or child.suffix.lower() in allow_exts:
                    findings.extend(audit_fn(child))
        elif p.is_file():
            findings.extend(audit_fn(p))

    if args.format == "sarif":
        payload = json.dumps(to_sarif(tool_name, tool_version, info_uri, findings), indent=2)
    elif args.format == "json":
        payload = json.dumps({"tool": tool_name, "count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2)
    else:
        payload = "PASS: No security misconfigurations detected." if not findings else "\n".join(
            f"[{f.severity.upper()}] {f.rule_id} {f.file}:{f.line} — {f.title} ({f.evidence})\n  Fix: {f.remediation}" for f in findings
        )
    if args.out:
        Path(args.out).write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    if args.fail_on != "none" and any(SEVERITY_ORDER.get(f.severity, 0) >= SEVERITY_ORDER[args.fail_on] for f in findings):
        sys.exit(2)


def audit_file(path: Path) -> List[Finding]:
    env, is_yaml, text = parse_env_or_compose(path)
    fname = str(path)
    findings: List[Finding] = []
    add = lambda rid, sev, t, ln, ev, rem, cwe, ref="": findings.append(Finding(rid, sev, t, fname, ln, ev, rem, cwe, ref))

    if "NC_AUTH_JWT_SECRET" not in env or is_placeholder_secret(env["NC_AUTH_JWT_SECRET"][0]):
        ln = env["NC_AUTH_JWT_SECRET"][1] if "NC_AUTH_JWT_SECRET" in env else 1
        add("NOCODB-001", "critical", "Missing or weak NC_AUTH_JWT_SECRET", ln, "Weak/missing JWT secret", "Set NC_AUTH_JWT_SECRET to >=32 random bytes.", "CWE-798")
    if "NC_PUBLIC_URL" in env and is_non_loopback_http(env["NC_PUBLIC_URL"][0]):
        add("NOCODB-002", "high", "Plaintext HTTP NC_PUBLIC_URL", env["NC_PUBLIC_URL"][1], env["NC_PUBLIC_URL"][0], "Serve NocoDB over HTTPS.", "CWE-319")
    if "NC_ALLOW_LOCAL_HOOKS" in env and env["NC_ALLOW_LOCAL_HOOKS"][0].lower() in ("true", "1"):
        add("NOCODB-003", "critical", "Local/private webhook targets allowed (SSRF risk)", env["NC_ALLOW_LOCAL_HOOKS"][1], "NC_ALLOW_LOCAL_HOOKS=true", "Set NC_ALLOW_LOCAL_HOOKS=false in production to prevent internal SSRF.", "CWE-918")
    if "NC_ATTACHMENT_FIELD_SIZE" in env:
        try:
            if int(env["NC_ATTACHMENT_FIELD_SIZE"][0]) > 104857600:
                add("NOCODB-004", "medium", "Excessive attachment upload limit (>100 MB)", env["NC_ATTACHMENT_FIELD_SIZE"][1], env["NC_ATTACHMENT_FIELD_SIZE"][0], "Cap NC_ATTACHMENT_FIELD_SIZE to mitigate DoS.", "CWE-770")
        except ValueError:
            pass
    if "NC_DISABLE_TELE" not in env or env["NC_DISABLE_TELE"][0].lower() not in ("true", "1"):
        add("NOCODB-005", "low", "Telemetry not explicitly disabled (NC_DISABLE_TELE)", 1, "NC_DISABLE_TELE unset/false", "Set NC_DISABLE_TELE=true for air-gapped or privacy-strict deployments.", "CWE-359")
    if "NC_SMTP_IGNORE_TLS" in env and env["NC_SMTP_IGNORE_TLS"][0].lower() in ("true", "1"):
        add("NOCODB-006", "high", "SMTP TLS disabled (NC_SMTP_IGNORE_TLS=true)", env["NC_SMTP_IGNORE_TLS"][1], "NC_SMTP_IGNORE_TLS=true", "Enforce SMTP TLS.", "CWE-319")
    if "NODE_TLS_REJECT_UNAUTHORIZED" in env and env["NODE_TLS_REJECT_UNAUTHORIZED"][0] == "0":
        add("NOCODB-007", "critical", "Node TLS verification disabled", env["NODE_TLS_REJECT_UNAUTHORIZED"][1], "NODE_TLS_REJECT_UNAUTHORIZED=0", "Remove NODE_TLS_REJECT_UNAUTHORIZED=0.", "CWE-295")
    if "NC_DB" in env and "sslmode=disable" in env["NC_DB"][0].lower():
        add("NOCODB-008", "high", "PostgreSQL TLS disabled in NC_DB", env["NC_DB"][1], "sslmode=disable", "Use sslmode=require or verify-full.", "CWE-319")
    if is_yaml:
        for idx, raw in enumerate(text.splitlines(), start=1):
            if re.search(r"image:\s*nocodb/nocodb:latest\b", raw):
                add("NOCODB-009", "medium", "Unpinned nocodb/nocodb:latest image", idx, raw.strip(), "Pin an explicit patched release tag.", "CWE-1104")
    return findings


if __name__ == "__main__":
    run_cli("nocodb-security-auditor", "1.0.0", "https://docs.nocodb.com/getting-started/self-hosted/environment-variables/", audit_file)
