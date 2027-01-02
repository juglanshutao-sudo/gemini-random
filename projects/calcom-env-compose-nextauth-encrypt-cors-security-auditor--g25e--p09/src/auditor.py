"""Hardened offline configuration security auditor with service-scoped Compose parser and SARIF 2.1.0."""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str  # critical, high, medium, low
    title: str
    file: str
    line: int
    evidence: str
    remediation: str
    cwe: str = ""
    advisory: str = ""


SEV_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}
SARIF_LEVEL = {"low": "note", "medium": "warning", "high": "error", "critical": "error"}
SARIF_SCORE = {"low": "3.0", "medium": "5.5", "high": "7.8", "critical": "9.5"}


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq: Dict[str, int] = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())


def strip_inline_comment_and_quotes(raw_val: str) -> str:
    """V2 Fix (R4 P1): Properly strip quotes and inline comments (space or tab before #)."""
    val = raw_val.strip()
    if not val:
        return ""
    if val[0] in ("'", '"'):
        q = val[0]
        end = val.find(q, 1)
        if end != -1:
            return val[1:end]
        return val.strip(q)
    # Unquoted: strip comment starting with # preceded by whitespace or immediately after value
    m = re.search(r"(?:^|\s)#", val)
    if m:
        val = val[: m.start()].strip()
    elif "#" in val and not val.startswith(("http://", "https://", "postgres", "mysql", "redis")):
        val = val.split("#", 1)[0].strip()
    return val.strip()


def expand_compose_default(val: str) -> Tuple[str, bool]:
    """V2 Fix (R4 P1): Expand ${VAR:-default} and ${VAR-default}; return (effective_val, is_pure_external_ref)."""
    v = val.strip()
    m = re.fullmatch(r"\$\{[A-Za-z_][A-Za-z0-9_]*:?-(.*)\}", v)
    if m:
        return m.group(1).strip(), False
    if re.fullmatch(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}|\$[A-Za-z_][A-Za-z0-9_]*", v):
        return v, True
    return v, False


def is_placeholder_secret(val: str, min_len: int = 16) -> bool:
    """V2 Fix (R4 P1): Detects hyphenated placeholders, common weak secrets, and ${VAR:-weak} defaults."""
    eff, is_ext = expand_compose_default(val)
    if is_ext:
        return False
    low = eff.lower()
    if len(eff) < min_len:
        return True
    bad = (
        "changeme", "change_me", "change-me", "secret", "password", "example",
        "replace", "default", "dummy", "test", "your_secret", "your-secret",
        "supersecret", "mysecret", "placeholder", "12345678", "qwerty",
    )
    if any(b in low for b in bad):
        return True
    if shannon_entropy(eff) < 3.0:
        return True
    return False


def is_non_loopback_http(url: str) -> bool:
    u, is_ext = expand_compose_default(url)
    if is_ext:
        return False
    u = u.lower()
    if not u.startswith("http://"):
        return False
    host = u[7:].split("/")[0].split(":")[0]
    return host not in ("localhost", "127.0.0.1", "::1", "0.0.0.0", "")


def parse_env_or_compose_scoped(text: str) -> Tuple[List[Tuple[str, Dict[str, Tuple[str, int]]]], List[Tuple[str, int]], List[Tuple[str, int]]]:
    """V2 Fix (R4 P0/P1): Service-scoped YAML/Compose & .env parser + ports & non-comment image extractor.
    Returns:
      - scopes: list of (scope_name, {KEY: (cleaned_val, line_no)})
      - exposed_ports: list of (port_spec, line_no) bound to 0.0.0.0 or bare host port
      - image_lines: list of (image_spec, line_no) outside comments
    """
    lines = text.splitlines()
    is_compose = any(re.match(r"^\s*services\s*:", ln) for ln in lines)
    exposed_ports: List[Tuple[str, int]] = []
    image_lines: List[Tuple[str, int]] = []

    if not is_compose:
        env: Dict[str, Tuple[str, int]] = {}
        for idx, raw_line in enumerate(lines, start=1):
            s = raw_line.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("export "):
                s = s[7:].strip()
            m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", s)
            if m:
                k = m.group(1)
                v = strip_inline_comment_and_quotes(m.group(2))
                env[k] = (v, idx)
        return [("dotenv", env)], exposed_ports, image_lines

    scopes_map: Dict[str, Dict[str, Tuple[str, int]]] = {}
    in_services = False
    cur_service = "global"
    svc_indent = -1
    cur_section = ""
    sec_indent = -1

    for idx, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))

        if re.match(r"^services\s*:", stripped) and indent == 0:
            in_services = True
            continue
        if in_services and indent == 0 and not stripped.startswith("-"):
            in_services = False
            cur_section = ""
            continue
        if not in_services:
            continue

        # Detect service name
        if svc_indent == -1 or indent <= svc_indent:
            m_svc = re.match(r"^([A-Za-z0-9_.-]+)\s*:\s*$", stripped)
            if m_svc:
                svc_indent = indent
                cur_service = m_svc.group(1)
                scopes_map.setdefault(cur_service, {})
                cur_section = ""
                sec_indent = -1
                continue

        # Detect service-level key (environment, ports, image, etc.)
        if indent > svc_indent and (sec_indent == -1 or indent <= sec_indent):
            m_img = re.match(r"^image\s*:\s*(.+)$", stripped)
            if m_img:
                image_lines.append((strip_inline_comment_and_quotes(m_img.group(1)), idx))
                cur_section = ""
                continue
            m_sec = re.match(r"^(environment|ports|labels|volumes|build)\s*:\s*$", stripped)
            if m_sec:
                cur_section = m_sec.group(1)
                sec_indent = indent
                continue
            cur_section = ""
            continue

        if cur_section == "environment" and indent > sec_indent:
            # List style: - KEY=VAL or - "KEY=VAL"
            m_list = re.match(r"^-\s+(.*)$", stripped)
            if m_list:
                item = m_list.group(1).strip()
                if item and item[0] in ("'", '"') and item[0] in item[1:]:
                    q = item[0]
                    item = item[1 : item.find(q, 1)]
                m_eq = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", item)
                if m_eq:
                    scopes_map[cur_service][m_eq.group(1)] = (strip_inline_comment_and_quotes(m_eq.group(2)), idx)
                continue
            # Map style: KEY: VAL
            m_kv = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(.*)$", stripped)
            if m_kv:
                scopes_map[cur_service][m_kv.group(1)] = (strip_inline_comment_and_quotes(m_kv.group(2)), idx)
        elif cur_section == "ports" and indent > sec_indent:
            m_p = re.match(r"^-\s+(.*)$", stripped)
            if m_p:
                spec = strip_inline_comment_and_quotes(m_p.group(1))
                if not spec.startswith(("127.0.0.1:", "[::1]:", "localhost:")):
                    exposed_ports.append((spec, idx))

    scopes = [(s, env) for s, env in scopes_map.items() if env] or [("compose", {})]
    return scopes, exposed_ports, image_lines


def to_sarif(tool_name: str, findings: List[Finding], rule_catalog: Dict[str, Tuple[str, str, str]]) -> dict:
    """V2 Fix (R4 P1/P2): Always emit full rule catalog, security-severity, and uriBaseId."""
    rules_list = []
    for rid, (sev, title, cwe) in rule_catalog.items():
        rules_list.append(
            {
                "id": rid,
                "shortDescription": {"text": title},
                "defaultConfiguration": {"level": SARIF_LEVEL.get(sev, "warning")},
                "properties": {
                    "security-severity": SARIF_SCORE.get(sev, "5.0"),
                    "tags": ["security", cwe] if cwe else ["security"],
                },
            }
        )
    results = []
    for f in findings:
        results.append(
            {
                "ruleId": f.rule_id,
                "level": SARIF_LEVEL.get(f.severity, "warning"),
                "message": {"text": f"{f.title}. Evidence: {f.evidence}. Fix: {f.remediation}"},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": f.file, "uriBaseId": "%SRCROOT%"},
                            "region": {"startLine": max(1, f.line)},
                        }
                    }
                ],
            }
        )
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [
            {
                "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": rules_list}},
                "results": results,
            }
        ],
    }


def run_cli(tool_name: str, audit_fn, rule_catalog: Dict[str, Tuple[str, str, str]], argv=None) -> int:
    ap = argparse.ArgumentParser(description=f"{tool_name} offline configuration security auditor")
    ap.add_argument("paths", nargs="+", help="Config files (.env, docker-compose.yml) or directories")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    ap.add_argument("--fail-on", choices=["low", "medium", "high", "critical", "none"], default="high")
    ap.add_argument("--out", help="Optional output file path")
    args = ap.parse_args(argv)

    files: List[Path] = []
    for p_str in args.paths:
        p = Path(p_str)
        if not p.exists():
            print(f"ERROR: Target path does not exist: {p_str}", file=sys.stderr)
            return 2
        if p.is_file():
            files.append(p)
        elif p.is_dir():
            for child in sorted(p.rglob("*")):
                if child.is_file() and (
                    child.name.startswith(".env")
                    or child.name.endswith((".env", ".yml", ".yaml"))
                ):
                    files.append(child)

    findings: List[Finding] = []
    for fpath in files:
        findings.extend(audit_fn(fpath))

    if args.format == "json":
        payload = json.dumps({"tool": tool_name, "findings": [asdict(f) for f in findings]}, indent=2)
    elif args.format == "sarif":
        payload = json.dumps(to_sarif(tool_name, findings, rule_catalog), indent=2)
    else:
        if not findings:
            payload = "PASS: No security misconfigurations detected."
        else:
            payload = "\n".join(
                f"[{f.severity.upper()}] {f.rule_id} {f.file}:{f.line} — {f.title} ({f.evidence})"
                for f in findings
            )

    if args.out:
        Path(args.out).write_text(payload, encoding="utf-8")
    else:
        print(payload)

    if args.fail_on == "none":
        return 0
    thresh = SEV_ORDER[args.fail_on]
    return 2 if any(SEV_ORDER.get(f.severity, 0) >= thresh for f in findings) else 0


RULE_CATALOG = {
    "CALCOM-001": ("critical", "Missing or weak NEXTAUTH_SECRET", "CWE-798"),
    "CALCOM-002": ("critical", "Missing or weak CALENDSO_ENCRYPTION_KEY (<24 chars or low entropy)", "CWE-798"),
    "CALCOM-003": ("critical", "Global TLS verification disabled (NODE_TLS_REJECT_UNAUTHORIZED=0)", "CWE-295"),
    "CALCOM-004": ("high", "Plaintext HTTP in NEXT_PUBLIC_WEBAPP_URL / NEXTAUTH_URL", "CWE-319"),
    "CALCOM-005": ("high", "Wildcard or plaintext HTTP CORS configuration (ALLOWED_ORIGINS)", "CWE-942"),
    "CALCOM-006": ("medium", "Disabled or permissive CSP_POLICY (none / unsafe-eval)", "CWE-693"),
    "CALCOM-007": ("high", "PostgreSQL TLS disabled or downgraded in DATABASE_URL", "CWE-319"),
    "CALCOM-008": ("medium", "Docker Compose port exposed on wildcard interface", "CWE-668"),
    "CALCOM-009": ("medium", "Unpinned Cal.com container image tag (:latest or untagged)", "CWE-1104"),
}


def audit_file(path: Path) -> List[Finding]:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    scopes, ports, images = parse_env_or_compose_scoped(raw)
    findings: List[Finding] = []
    fstr = str(path)

    for scope_name, env in scopes:
        pfx = f"[{scope_name}] " if scope_name != "dotenv" else ""
        if "NEXTAUTH_SECRET" not in env or is_placeholder_secret(env["NEXTAUTH_SECRET"][0], min_len=24):
            ln = env["NEXTAUTH_SECRET"][1] if "NEXTAUTH_SECRET" in env else 1
            findings.append(Finding("CALCOM-001", "critical", "Missing or weak NEXTAUTH_SECRET", fstr, ln, f"{pfx}NEXTAUTH_SECRET", "Generate >=32-byte random NEXTAUTH_SECRET (openssl rand -base64 32).", "CWE-798", "CVE-2025-66489"))
        if "CALENDSO_ENCRYPTION_KEY" not in env or is_placeholder_secret(env["CALENDSO_ENCRYPTION_KEY"][0], min_len=24):
            ln = env["CALENDSO_ENCRYPTION_KEY"][1] if "CALENDSO_ENCRYPTION_KEY" in env else 1
            findings.append(Finding("CALCOM-002", "critical", "Missing or weak CALENDSO_ENCRYPTION_KEY", fstr, ln, f"{pfx}CALENDSO_ENCRYPTION_KEY", "Generate >=24-byte random key (openssl rand -base64 24).", "CWE-798"))
        if "NODE_TLS_REJECT_UNAUTHORIZED" in env:
            eff, _ = expand_compose_default(env["NODE_TLS_REJECT_UNAUTHORIZED"][0])
            if eff == "0":
                findings.append(Finding("CALCOM-003", "critical", "Global Node.js TLS verification disabled", fstr, env["NODE_TLS_REJECT_UNAUTHORIZED"][1], f"{pfx}NODE_TLS_REJECT_UNAUTHORIZED=0", "Remove NODE_TLS_REJECT_UNAUTHORIZED=0; install CA certs properly.", "CWE-295"))
        for urlk in ("NEXT_PUBLIC_WEBAPP_URL", "NEXTAUTH_URL"):
            if urlk in env and is_non_loopback_http(env[urlk][0]):
                findings.append(Finding("CALCOM-004", "high", f"{urlk} uses plaintext HTTP", fstr, env[urlk][1], f"{pfx}{urlk}={env[urlk][0]}", f"Use https:// for {urlk}.", "CWE-319"))
        for corsk in ("ALLOWED_ORIGINS", "CALCOM_CORS_ORIGINS"):
            if corsk in env:
                eff, _ = expand_compose_default(env[corsk][0])
                if "*" in eff or any(is_non_loopback_http(part.strip()) for part in eff.split(",")):
                    findings.append(Finding("CALCOM-005", "high", "Wildcard or insecure CORS origins", fstr, env[corsk][1], f"{pfx}{corsk}={eff}", "Restrict CORS origins to trusted https:// domains.", "CWE-942"))
        if "CSP_POLICY" in env:
            eff, _ = expand_compose_default(env["CSP_POLICY"][0])
            low = eff.lower()
            if low in ("none", "false", "disabled", "") or "unsafe-eval" in low:
                findings.append(Finding("CALCOM-006", "medium", "Disabled or overly permissive CSP_POLICY", fstr, env["CSP_POLICY"][1], f"{pfx}CSP_POLICY={eff}", "Enforce strict CSP without unsafe-eval.", "CWE-693"))
        if "DATABASE_URL" in env:
            eff, _ = expand_compose_default(env["DATABASE_URL"][0])
            if any(m in eff.lower() for m in ("sslmode=disable", "sslmode=allow", "sslmode=prefer")):
                findings.append(Finding("CALCOM-007", "high", "PostgreSQL TLS disabled or downgraded", fstr, env["DATABASE_URL"][1], f"{pfx}DATABASE_URL weak sslmode", "Set sslmode=require or verify-full.", "CWE-319"))

    for spec, ln in ports:
        findings.append(Finding("CALCOM-008", "medium", "Compose port exposed on wildcard interface", fstr, ln, f"ports: {spec}", "Bind to 127.0.0.1:3000:3000 behind TLS proxy.", "CWE-668"))
    for img, ln in images:
        if re.match(r"^(?:[\w.-]+/)?calcom/cal\.com(?::latest)?$", img):
            findings.append(Finding("CALCOM-009", "medium", "Unpinned Cal.com image tag", fstr, ln, f"image: {img}", "Pin Cal.com release >=5.9.8 (fixes CVE-2025-66489, CVE-2026-9304).", "CWE-1104"))
    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("calcom-security-auditor", audit_file, RULE_CATALOG))
