"""Offline GitLab CE/EE self-managed gitlab.rb hardening auditor (V2, CVE-2026-97229)."""
from __future__ import annotations
import argparse, json, re, sys
from typing import Dict, List, Optional, Tuple

def strip_unquoted_comment(line: str, markers: str = "#") -> str:
    in_s = False
    in_d = False
    for i, ch in enumerate(line):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch in markers and not in_s and not in_d:
            return line[:i]
    return line


def to_sarif(tool_name: str, findings: list, target: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0"}},
            "results": [{
                "ruleId": f["rule_id"],
                "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
                "message": {"text": f"{f['title']} ({f['cve']}): {f['detail']} Remediation: {f['remediation']}"},
                "locations": [{"physicalLocation": {
                    "artifactLocation": {"uri": target},
                    "region": {"startLine": max(1, int(f.get("line", 1)))}
                }}]
            } for f in findings]
        }]
    }


def _parse_ver(s: str) -> Optional[Tuple[int, int, int, bool]]:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)(?:[-.](?:rc|alpha|beta|pre|dev)[\w.-]*)?", s, re.IGNORECASE)
    if not m:
        return None
    is_pre = bool(re.search(r"[-.](?:rc|alpha|beta|pre|dev)", m.group(0), re.IGNORECASE))
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), is_pre


def _is_vuln_cve_2026_97229(v: Tuple[int, int, int, bool]) -> bool:
    maj, mn, pat, pre = v
    if maj != 19:
        return False
    if mn == 2:
        return (pat < 8) or (pat == 8 and pre)
    if mn == 3:
        return (pat < 4) or (pat == 4 and pre)
    if mn == 4:
        return (pat < 2) or (pat == 2 and pre)
    return False


def audit_config(text: str) -> List[Dict]:
    findings: List[Dict] = []
    ver_found, ver_line = None, 1
    signup_enabled, signup_line = None, 1
    public_projects_allowed = True
    ext_url_val, ext_url_line = None, 1
    secret_val, secret_line = None, 1

    for idx, raw in enumerate(text.splitlines(), 1):
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            vm = re.search(r"gitlab[_\s-]?version\s*[:=]\s*['\"]?([0-9]+\.[0-9]+\.[0-9]+[^\s'\"]*)", stripped, re.IGNORECASE)
            if vm:
                ver_found, ver_line = vm.group(1), idx
            continue
        code = strip_unquoted_comment(raw, "#").strip()
        if not code:
            continue
        vm = re.search(r"gitlab_version\s*[:=]\s*['\"]?([0-9]+\.[0-9]+\.[0-9]+[^\s'\"]*)['\"]?", code, re.IGNORECASE)
        if vm:
            ver_found, ver_line = vm.group(1), idx
        if re.search(r"gitlab_rails\[['\"]gitlab_signup_enabled['\"]\]\s*=\s*true\b", code, re.IGNORECASE):
            signup_enabled, signup_line = True, idx
        elif re.search(r"gitlab_rails\[['\"]gitlab_signup_enabled['\"]\]\s*=\s*false\b", code, re.IGNORECASE):
            signup_enabled, signup_line = False, idx
        rm = re.search(r"gitlab_rails\[['\"]restricted_visibility_levels['\"]\]\s*=\s*\[(.*)\]", code, re.IGNORECASE)
        if rm:
            public_projects_allowed = not bool(re.search(r"['\"]public['\"]", rm.group(1), re.IGNORECASE))
        if re.search(r"gitlab_rails\[['\"]gitlab_default_projects_features_visibility['\"]\]\s*=\s*['\"]private['\"]", code, re.IGNORECASE):
            public_projects_allowed = False
        um = re.match(r"external_url\s*(?:\(\s*)?['\"](https?://[^'\"]+)['\"]\s*\)?", code, re.IGNORECASE)
        if um:
            ext_url_val, ext_url_line = um.group(1), idx
        sm = re.search(r"gitlab_rails\[['\"]secret_key_base['\"]\]\s*=\s*['\"]([^'\"]*)['\"]", code)
        if sm:
            secret_val, secret_line = sm.group(1), idx

    pv = _parse_ver(ver_found) if ver_found else None
    is_vuln = bool(pv and _is_vuln_cve_2026_97229(pv))
    if is_vuln:
        findings.append({
            "rule_id": "GLB-001", "severity": "CRITICAL", "cve": "CVE-2026-97229",
            "title": "Vulnerable self-managed GitLab release (CVSS 10.0 CI/CD regex compiler RCE)",
            "detail": f"GitLab {ver_found} is affected by CVE-2026-97229 (fixed in 19.2.8, 19.3.4, 19.4.2).",
            "remediation": "Upgrade GitLab CE/EE immediately to 19.2.8+, 19.3.4+, or 19.4.2+.",
            "line": ver_line,
        })
    if signup_enabled is True:
        findings.append({
            "rule_id": "GLB-002", "severity": "HIGH", "cve": "CVE-2026-97229",
            "title": "Open self-registration enables unauthenticated CVE-2026-97229 exploitation",
            "detail": "gitlab_signup_enabled = true allows anonymous attackers to register and create public CI projects.",
            "remediation": "Set gitlab_rails['gitlab_signup_enabled'] = false and require admin approval.",
            "line": signup_line,
        })
    if public_projects_allowed and is_vuln:
        findings.append({
            "rule_id": "GLB-003", "severity": "HIGH", "cve": "CVE-2026-97229",
            "title": "Public project visibility not restricted on vulnerable GitLab instance",
            "detail": "Unrestricted public projects expose the .gitlab-ci.yml exploit delivery path.",
            "remediation": "Restrict 'public' in gitlab_rails['restricted_visibility_levels'] = ['public'].",
            "line": ver_line,
        })
    if ext_url_val and ext_url_val.lower().startswith("http://"):
        findings.append({
            "rule_id": "GLB-004", "severity": "HIGH", "cve": "CWE-319",
            "title": "Plaintext HTTP external_url configured",
            "detail": f"external_url '{ext_url_val}' serves GitLab without TLS.",
            "remediation": "Switch external_url to https:// with valid TLS certificates.",
            "line": ext_url_line,
        })
    if secret_val is not None:
        sv = secret_val.strip()
        if len(sv) < 32 or sv.lower() in ("changeme", "secret", "gitlab_secret", "default"):
            findings.append({
                "rule_id": "GLB-005", "severity": "HIGH", "cve": "CWE-798",
                "title": "Weak or default secret_key_base configured",
                "detail": "gitlab_rails['secret_key_base'] is empty/whitespace, too short (<32 chars), or default.",
                "remediation": "Generate a 128-hex-char cryptographic secret via `openssl rand -hex 64`.",
                "line": secret_line,
            })
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="GitLab self-managed hardening auditor (CVE-2026-97229)")
    ap.add_argument("config", help="Path to gitlab.rb")
    ap.add_argument("--sarif", action="store_true", help="Emit SARIF 2.1.0")
    args = ap.parse_args()
    try:
        with open(args.config, "r", encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        print(f"Error reading {args.config}: {e}", file=sys.stderr)
        return 1
    findings = audit_config(text)
    if args.sarif:
        print(json.dumps(to_sarif("gitlab-ci-selfmanaged-hardening-auditor", findings, args.config), indent=2))
    else:
        print(json.dumps({"target": args.config, "findings": findings}, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
