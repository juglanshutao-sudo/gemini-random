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

    if "NEXTAUTH_SECRET" not in env or is_placeholder_secret(env["NEXTAUTH_SECRET"][0]):
        ln = env["NEXTAUTH_SECRET"][1] if "NEXTAUTH_SECRET" in env else 1
        add("CALCOM-001", "critical", "Missing or weak NEXTAUTH_SECRET", ln, "Weak/missing NEXTAUTH_SECRET", "Generate 32-byte key via `openssl rand -base64 32`.", "CWE-798")
    if "CALENDSO_ENCRYPTION_KEY" not in env or is_placeholder_secret(env["CALENDSO_ENCRYPTION_KEY"][0]):
        ln = env["CALENDSO_ENCRYPTION_KEY"][1] if "CALENDSO_ENCRYPTION_KEY" in env else 1
        add("CALCOM-002", "critical", "Missing or weak CALENDSO_ENCRYPTION_KEY", ln, "Weak/missing encryption key", "Generate 24+ byte random key via `openssl rand -base64 24`.", "CWE-798")
    if "NEXTAUTH_SECRET" in env and "CALENDSO_ENCRYPTION_KEY" in env and env["NEXTAUTH_SECRET"][0] == env["CALENDSO_ENCRYPTION_KEY"][0]:
        add("CALCOM-003", "high", "NEXTAUTH_SECRET and CALENDSO_ENCRYPTION_KEY reuse identical value", env["CALENDSO_ENCRYPTION_KEY"][1], "Key reuse", "Use independent random secrets.", "CWE-321")
    for k in ("NEXT_PUBLIC_WEBAPP_URL", "NEXTAUTH_URL"):
        if k in env and is_non_loopback_http(env[k][0]):
            add("CALCOM-004", "high", f"Plaintext HTTP {k}", env[k][1], env[k][0], f"Use https:// for {k}.", "CWE-319")
    if "NODE_TLS_REJECT_UNAUTHORIZED" in env and env["NODE_TLS_REJECT_UNAUTHORIZED"][0] == "0":
        add("CALCOM-005", "critical", "Node TLS verification disabled", env["NODE_TLS_REJECT_UNAUTHORIZED"][1], "NODE_TLS_REJECT_UNAUTHORIZED=0", "Remove NODE_TLS_REJECT_UNAUTHORIZED=0.", "CWE-295")
    if "CSP_POLICY" in env and env["CSP_POLICY"][0].lower() in ("none", "false", "disabled", ""):
        add("CALCOM-006", "high", "Content-Security-Policy disabled", env["CSP_POLICY"][1], f"CSP_POLICY={env['CSP_POLICY'][0]}", "Enable strict CSP_POLICY=strict.", "CWE-693")
    if "DATABASE_URL" in env and "sslmode=disable" in env["DATABASE_URL"][0].lower():
        add("CALCOM-007", "high", "PostgreSQL TLS disabled in DATABASE_URL", env["DATABASE_URL"][1], "sslmode=disable", "Use sslmode=require or verify-full.", "CWE-319")
    if "CRON_API_KEY" in env and is_placeholder_secret(env["CRON_API_KEY"][0]):
        add("CALCOM-008", "high", "Weak CRON_API_KEY", env["CRON_API_KEY"][1], "Weak CRON_API_KEY", "Generate high-entropy CRON_API_KEY to protect scheduled endpoints.", "CWE-798")
    return findings


if __name__ == "__main__":
    run_cli("calcom-security-auditor", "1.0.0", "https://cal.com/docs/developing/guides/self-hosting", audit_file)
