"""Trigger.dev Self-Hosted Docker Compose & .env Hardening Auditor (CVE-2026-114087)."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List, Tuple

TOOL_NAME = "trigger-dev-auditor"
TOOL_VERSION = "1.0.0"
INFO_URI = "https://nvd.nist.gov/vuln/detail/CVE-2026-114087"

DEFAULT_MAGIC_SECRETS = {
    "changeme", "secret", "magic_link_secret", "very-secret-key",
    "a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4", "default-magic-link-secret",
    "supersecret", "trigger-dev-default-secret",
}
WEAK_DB_PASSWORDS = {"postgres", "password", "changeme", "clickhouse", "trigger", "admin", "root", ""}


def parse_semver(tag: str) -> Tuple[int, int, int] | None:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", tag)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def parse_env_text(text: str) -> List[Tuple[int, str, str]]:
    out: List[Tuple[int, str, str]] = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if v and v[0] in ('"', "'") and len(v) >= 2 and v[-1] == v[0]:
            v = v[1:-1]
        else:
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
        out.append((lineno, k, v))
    return out


def audit_config(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    lines = text.splitlines()

    # 1. Check Trigger.dev image version (< 4.5.6 vulnerable to CVE-2026-114087)
    for lineno, raw in enumerate(lines, 1):
        m = re.search(r"image:\s*['\"]?([^'\"\s#]+)['\"]?", raw)
        if m:
            img = m.group(1)
            if "triggerdotdev/trigger.dev" in img.lower() or "ghcr.io/triggerdotdev" in img.lower():
                if ":" in img:
                    tag = img.rsplit(":", 1)[1]
                    sv = parse_semver(tag)
                    if tag in ("latest", "v4") or (sv is not None and sv < (4, 5, 6)):
                        findings.append({
                            "rule_id": "TRG-001",
                            "severity": "CRITICAL",
                            "cve": "CVE-2026-114087",
                            "title": "Vulnerable Trigger.dev image version (< 4.5.6)",
                            "detail": f"Image '{img}' is vulnerable or unpinned; CVE-2026-114087 is fixed in 4.5.6+.",
                            "remediation": "Pin Trigger.dev webapp and worker images to >= 4.5.6.",
                            "line": lineno,
                        })

    # 2. Check environment variables in .env or compose environment lines
    env_map: Dict[str, Tuple[int, str]] = {}
    for lineno, raw in enumerate(lines, 1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("- "):
            s = s[2:].strip()
        if "=" in s and not s.startswith("image:") and not s.startswith("ports:"):
            k, v = s.split("=", 1)
            k = k.strip().strip("'\"")
            v = v.strip()
            if v and v[0] in ('"', "'") and len(v) >= 2 and v[-1] == v[0]:
                v = v[1:-1]
            else:
                v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
            if re.fullmatch(r"[A-Z][A-Z0-9_]*", k):
                env_map[k] = (lineno, v)
        elif ":" in s and not s.startswith(("http:", "https:", "ports:", "image:", "services:")):
            k, v = s.split(":", 1)
            k = k.strip()
            if re.fullmatch(r"[A-Z][A-Z0-9_]*", k):
                v = v.strip().strip("'\"")
                v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
                env_map[k] = (lineno, v)

    # TRG-002: Default/weak MAGIC_LINK_SECRET
    if "MAGIC_LINK_SECRET" in env_map:
        ln, val = env_map["MAGIC_LINK_SECRET"]
        if val.lower() in DEFAULT_MAGIC_SECRETS or len(val) < 32:
            findings.append({
                "rule_id": "TRG-002",
                "severity": "CRITICAL",
                "cve": "CVE-2026-114087",
                "title": "Default or short MAGIC_LINK_SECRET enables auth bypass",
                "detail": f"MAGIC_LINK_SECRET (len={len(val)}) is weak or copied from .env.example.",
                "remediation": "Generate a >= 32-byte cryptographically random hex MAGIC_LINK_SECRET.",
                "line": ln,
            })

    # TRG-003: Missing or empty WHITELISTED_EMAILS allows open account signup
    if "WHITELISTED_EMAILS" not in env_map or not env_map["WHITELISTED_EMAILS"][1].strip():
        ln = env_map["WHITELISTED_EMAILS"][0] if "WHITELISTED_EMAILS" in env_map else 1
        findings.append({
            "rule_id": "TRG-003",
            "severity": "HIGH",
            "cve": "CVE-2026-114087",
            "title": "WHITELISTED_EMAILS unset allows arbitrary account creation",
            "detail": "Without WHITELISTED_EMAILS, forged or unauthorized sign-ins auto-provision accounts.",
            "remediation": "Set WHITELISTED_EMAILS to an explicit regex/list of authorized operator emails.",
            "line": ln,
        })

    # TRG-004: Weak Postgres / Redis / ClickHouse credentials
    for key in ("POSTGRES_PASSWORD", "CLICKHOUSE_PASSWORD", "REDIS_PASSWORD"):
        if key in env_map:
            ln, val = env_map[key]
            if val.lower() in WEAK_DB_PASSWORDS or len(val) < 16:
                findings.append({
                    "rule_id": "TRG-004",
                    "severity": "HIGH",
                    "cve": "CVE-2026-114087",
                    "title": f"Weak or default backend credential in {key}",
                    "detail": f"{key} uses a default or short password accessible from runner containers.",
                    "remediation": f"Rotate {key} to a unique >= 16-character secret and segment runner networks.",
                    "line": ln,
                })

    # TRG-005: Unauthenticated Redis URL or 0.0.0.0 exposed backend ports
    if "REDIS_URL" in env_map:
        ln, val = env_map["REDIS_URL"]
        if val.startswith("redis://") and "@" not in val:
            findings.append({
                "rule_id": "TRG-005",
                "severity": "HIGH",
                "cve": "CVE-2026-114087",
                "title": "Unauthenticated REDIS_URL configured",
                "detail": "REDIS_URL lacks credentials (no user/password before '@').",
                "remediation": "Enable Redis requirepass and authenticate via rediss://:password@host:6379.",
                "line": ln,
            })

    # TRG-006: Exposed datastore ports on 0.0.0.0
    for lineno, raw in enumerate(lines, 1):
        m = re.search(r"['\"]?(?:0\.0\.0\.0:)?(\d+):(5432|6379|8123|9000)['\"]?", raw)
        if m and "127.0.0.1:" not in raw and "::1" not in raw:
            findings.append({
                "rule_id": "TRG-006",
                "severity": "MEDIUM",
                "cve": "CVE-2026-114087",
                "title": f"Datastore port {m.group(2)} bound on all interfaces",
                "detail": f"Port mapping '{m.group(0)}' exposes backend datastore beyond localhost/internal network.",
                "remediation": "Bind datastore ports to 127.0.0.1 or remove host port publishing entirely.",
                "line": lineno,
            })

    return findings


def build_sarif(tool_name: str, tool_version: str, info_uri: str, findings: list, target: str) -> dict:
    rules = []
    seen = set()
    results = []
    sev_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    for f in findings:
        rid = f["rule_id"]
        if rid not in seen:
            seen.add(rid)
            rules.append({
                "id": rid,
                "name": rid,
                "shortDescription": {"text": f["title"]},
                "help": {"text": f["remediation"]},
                "properties": {"severity": f["severity"], "cve": f.get("cve", "")},
            })
        results.append({
            "ruleId": rid,
            "level": sev_map.get(f["severity"], "warning"),
            "message": {"text": f["detail"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": target},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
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
                    "rules": rules,
                }
            },
            "results": results,
        }],
    }


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit Trigger.dev Docker Compose / .env for CVE-2026-114087.")
    ap.add_argument("target", help="Path to docker-compose.yml or .env file")
    ap.add_argument("--sarif", action="store_true", help="Output SARIF 2.1.0 JSON")
    ap.add_argument("--json", action="store_true", help="Output structured JSON")
    args = ap.parse_args(argv)
    with open(args.target, encoding="utf-8") as f:
        text = f.read()
    findings = audit_config(text)
    if args.sarif:
        print(json.dumps(build_sarif(TOOL_NAME, TOOL_VERSION, INFO_URI, findings, args.target), indent=2))
    elif args.json:
        print(json.dumps({"tool": TOOL_NAME, "target": args.target, "findings": findings}, indent=2))
    else:
        for item in findings:
            print(f"[{item['severity']}] {item['rule_id']} (L{item['line']}): {item['title']} - {item['detail']}")
        print(f"Total findings: {len(findings)}")
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
