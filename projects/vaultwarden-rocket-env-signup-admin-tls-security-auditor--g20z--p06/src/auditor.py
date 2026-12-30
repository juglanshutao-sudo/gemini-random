"""Vaultwarden .env / config.json Security Auditor CLI (Text/JSON/SARIF 2.1.0)."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def to_sarif(tool_name: str, findings: list[dict], target: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0"}},
            "results": [
                {
                    "ruleId": f["rule_id"],
                    "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
                    "message": {"text": f["message"]},
                    "locations": [{"physicalLocation": {"artifactLocation": {"uri": target}, "region": {"startLine": max(1, int(f.get("line", 1)))}}}],
                }
                for f in findings
            ],
        }],
    }


ARGON2_RE = re.compile(r"^\$argon2(id|i|d)\$v=\d+\$m=\d+,t=\d+,p=\d+\$")


def _parse_input(text: str) -> dict[str, tuple[str, int]]:
    s = text.strip()
    if s.startswith("{"):
        obj = json.loads(s)
        return {k.upper(): (str(v), 1) for k, v in obj.items() if v is not None}
    out: dict[str, tuple[str, int]] = {}
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        v = v.strip()
        if (len(v) >= 2) and ((v[0] == v[-1] == '"') or (v[0] == v[-1] == "'")):
            v = v[1:-1]
        out[k.strip().upper()] = (v, idx)
    return out


def audit_vaultwarden(text: str) -> list[dict]:
    cfg = _parse_input(text)
    findings: list[dict] = []

    def get_bool(key: str, default: bool) -> tuple[bool, int]:
        if key not in cfg:
            return default, 1
        v, ln = cfg[key]
        return v.strip().lower() in ("true", "1", "yes", "on"), ln

    signups, ln = get_bool("SIGNUPS_ALLOWED", True)
    if signups:
        findings.append({"rule_id": "VW-AUTH-001", "severity": "HIGH", "line": ln,
                         "message": "SIGNUPS_ALLOWED=true allows arbitrary public account registration."})

    if "ADMIN_TOKEN" in cfg:
        tok, ln = cfg["ADMIN_TOKEN"]
        tok_norm = tok.replace("$$", "$")
        if tok and not ARGON2_RE.match(tok_norm):
            findings.append({"rule_id": "VW-ADMIN-001", "severity": "CRITICAL", "line": ln,
                             "message": "ADMIN_TOKEN is plaintext instead of an Argon2 PHC hash string."})

    if "DOMAIN" in cfg:
        dom, ln = cfg["DOMAIN"]
        if dom.lower().startswith("http://"):
            findings.append({"rule_id": "VW-TLS-001", "severity": "HIGH", "line": ln,
                             "message": f"DOMAIN uses plaintext http:// ({dom}); Bitwarden WebCrypto requires HTTPS."})

    hints, ln = get_bool("SHOW_PASSWORD_HINT", True)
    if hints:
        findings.append({"rule_id": "VW-AUTH-002", "severity": "MEDIUM", "line": ln,
                         "message": "SHOW_PASSWORD_HINT=true exposes master password hints on the login page."})

    if "SMTP_SECURITY" in cfg:
        sec, ln = cfg["SMTP_SECURITY"]
        if sec.strip().lower() == "off":
            findings.append({"rule_id": "VW-SMTP-001", "severity": "HIGH", "line": ln,
                             "message": "SMTP_SECURITY=off transmits password reset and 2FA emails in plaintext."})

    if "ROCKET_ADDRESS" in cfg:
        addr, ln = cfg["ROCKET_ADDRESS"]
        if addr.strip() in ("0.0.0.0", "::") and "ROCKET_TLS" not in cfg:
            findings.append({"rule_id": "VW-NET-001", "severity": "MEDIUM", "line": ln,
                             "message": f"ROCKET_ADDRESS={addr} binds all interfaces without ROCKET_TLS (ensure reverse proxy isolation)."})

    return findings


def main():
    ap = argparse.ArgumentParser(description="Vaultwarden .env / config.json Security Auditor")
    ap.add_argument("path")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    args = ap.parse_args()
    findings = audit_vaultwarden(Path(args.path).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("vaultwarden-auditor", findings, args.path), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")


if __name__ == "__main__":
    main()
