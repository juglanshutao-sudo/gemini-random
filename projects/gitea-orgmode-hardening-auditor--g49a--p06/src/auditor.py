"""Offline Gitea app.ini hardening auditor (V2, CVE-2026-59774)."""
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


def _is_vuln_cve_2026_59774(v: Tuple[int, int, int, bool]) -> bool:
    maj, mn, pat, pre = v
    if (maj, mn, pat) < (1, 22, 1):
        return False
    if (maj, mn, pat) < (1, 27, 1):
        return True
    return (maj, mn, pat) == (1, 27, 1) and pre


def audit_config(text: str) -> List[Dict]:
    findings: List[Dict] = []
    section = ""
    ver_str, ver_line = None, 1
    req_signin, req_signin_line = None, 1
    disable_reg, disable_reg_line = None, 1
    protocol_val, protocol_line = None, 1
    tokens: Dict[str, Tuple[str, int]] = {}

    for idx, raw in enumerate(text.splitlines(), 1):
        s_raw = raw.strip()
        if not s_raw:
            continue
        if s_raw.startswith("#") or s_raw.startswith(";"):
            vm = re.search(r"gitea[_\s-]?version\s*[:=]\s*([0-9]+\.[0-9]+\.[0-9]+[^\s]*)", s_raw, re.IGNORECASE)
            if vm:
                ver_str, ver_line = vm.group(1), idx
            continue
        s = strip_unquoted_comment(raw, "#;").strip()
        if not s:
            continue
        sm = re.match(r"^\[([^\]]+)\]$", s)
        if sm:
            section = sm.group(1).strip().lower()
            continue
        if "=" not in s:
            continue
        k, v = [x.strip() for x in s.split("=", 1)]
        kl = k.lower()
        unq = v.strip().strip("'\"")
        vl = unq.lower()
        if kl == "gitea_version":
            ver_str, ver_line = unq, idx
        elif section == "service" and kl == "require_signin_view":
            if vl in ("true", "false"):
                req_signin, req_signin_line = (vl == "true"), idx
        elif section == "service" and kl == "disable_registration":
            if vl in ("true", "false"):
                disable_reg, disable_reg_line = (vl == "true"), idx
        elif section == "server" and kl == "protocol":
            protocol_val, protocol_line = vl, idx
        elif section == "security" and kl in ("internal_token", "secret_key"):
            tokens[k.upper()] = (unq, idx)

    if ver_str:
        pv = _parse_ver(ver_str)
        if pv and _is_vuln_cve_2026_59774(pv):
            findings.append({
                "rule_id": "GTE-001", "severity": "CRITICAL", "cve": "CVE-2026-59774",
                "title": "Gitea 1.22.1-1.27.0 vulnerable to unauthenticated Org-mode arbitrary file read",
                "detail": f"Gitea {ver_str} allows #+INCLUDE file read via POST /{{owner}}/{{repo}}/markup on public repos.",
                "remediation": "Upgrade Gitea to 1.27.1+ immediately and rotate INTERNAL_TOKEN.",
                "line": ver_line,
            })
    if req_signin is False:
        findings.append({
            "rule_id": "GTE-002", "severity": "HIGH", "cve": "CVE-2026-59774",
            "title": "Anonymous public repository viewing enabled (REQUIRE_SIGNIN_VIEW = false)",
            "detail": "Public repositories allow unauthenticated Org-mode markup exploitation.",
            "remediation": "Set [service] REQUIRE_SIGNIN_VIEW = true until patched.",
            "line": req_signin_line,
        })
    if disable_reg is False:
        findings.append({
            "rule_id": "GTE-003", "severity": "MEDIUM", "cve": "CWE-284",
            "title": "Open self-registration enabled (DISABLE_REGISTRATION = false)",
            "detail": "Unrestricted registration lets attackers create public repositories on self-hosted Gitea.",
            "remediation": "Set [service] DISABLE_REGISTRATION = true.",
            "line": disable_reg_line,
        })
    if protocol_val == "http":
        findings.append({
            "rule_id": "GTE-004", "severity": "HIGH", "cve": "CWE-319",
            "title": "Plaintext HTTP server protocol configured",
            "detail": "[server] PROTOCOL = http serves credentials and tokens without TLS.",
            "remediation": "Set PROTOCOL = https (or terminate TLS strictly at a loopback reverse proxy).",
            "line": protocol_line,
        })
    for k, (val, lno) in tokens.items():
        sv = val.strip()
        if len(sv) < 24 or sv.lower() in ("changeme", "secret", "gitea_secret"):
            findings.append({
                "rule_id": "GTE-005", "severity": "HIGH", "cve": "CVE-2026-59774",
                "title": f"Weak or default [security] {k} value",
                "detail": f"{k} is empty/whitespace, shorter than 24 characters, or uses a placeholder.",
                "remediation": "Regenerate via `gitea generate secret INTERNAL_TOKEN` / `SECRET_KEY`.",
                "line": lno,
            })
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="Gitea app.ini hardening auditor (CVE-2026-59774)")
    ap.add_argument("config", help="Path to app.ini")
    ap.add_argument("--sarif", action="store_true")
    args = ap.parse_args()
    try:
        with open(args.config, "r", encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        print(f"Error reading {args.config}: {e}", file=sys.stderr)
        return 1
    findings = audit_config(text)
    if args.sarif:
        print(json.dumps(to_sarif("gitea-orgmode-hardening-auditor", findings, args.config), indent=2))
    else:
        print(json.dumps({"target": args.config, "findings": findings}, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
