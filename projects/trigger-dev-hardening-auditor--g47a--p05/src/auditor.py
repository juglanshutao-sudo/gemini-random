"""Trigger.dev Self-Hosted Docker Compose & .env Hardening Auditor (V2, CVE-2026-114087)."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List, Tuple
from urllib.parse import urlparse

TOOL_NAME = "trigger-dev-auditor"
TOOL_VERSION = "1.1.0"
INFO_URI = "https://nvd.nist.gov/vuln/detail/CVE-2026-114087"

DEFAULT_MAGIC_SECRETS = {
    "changeme", "secret", "magic_link_secret", "very-secret-key",
    "a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4", "default-magic-link-secret",
    "supersecret", "trigger-dev-default-secret",
}
WEAK_DB_PASSWORDS = {"postgres", "password", "changeme", "clickhouse", "trigger", "admin", "root", ""}


def parse_semver_with_pre(tag: str) -> Tuple[int, int, int, int] | None:
    """Returns (major, minor, patch, is_stable) where is_stable=0 for prereleases."""
    m = re.search(r"(\d+)\.(\d+)\.(\d+)(-[A-Za-z0-9._-]+)?", tag)
    if not m:
        return None
    is_stable = 0 if m.group(4) else 1
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), is_stable


def strip_unquoted_comment(line: str) -> str:
    in_s, in_d = False, False
    for idx, ch in enumerate(line):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d:
            if idx == 0 or line[idx - 1].isspace():
                return line[:idx].rstrip()
    return line.rstrip()


def audit_config(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    lines = text.splitlines()
    in_ports = False
    ports_indent = -1
    env_entries: List[Tuple[int, str, str]] = []
    has_magic_secret = False
    has_whitelist = False

    for lineno, raw in enumerate(lines, 1):
        clean = strip_unquoted_comment(raw)
        s = clean.strip()
        if not s:
            continue
        indent = len(clean) - len(clean.lstrip(" "))

        if re.match(r"^ports:\s*$", s):
            in_ports = True
            ports_indent = indent
            continue
        if in_ports and indent <= ports_indent and not s.startswith("-"):
            in_ports = False

        # TRG-001: Vulnerable or unpinned Trigger.dev image
        m_img = re.search(r"^image:\s*['\"]?([^'\"\s]+)['\"]?", s)
        if m_img:
            img = m_img.group(1)
            low = img.lower()
            if "triggerdotdev/trigger.dev" in low or "ghcr.io/triggerdotdev" in low:
                tag = img.rsplit(":", 1)[1] if ":" in img.rsplit("/", 1)[-1] else "latest"
                sv = parse_semver_with_pre(tag)
                is_vuln = (
                    sv is None
                    or sv < (4, 5, 6, 1)
                )
                if is_vuln:
                    findings.append({
                        "rule_id": "TRG-001",
                        "severity": "CRITICAL",
                        "cve": "CVE-2026-114087",
                        "title": "Vulnerable or unpinned Trigger.dev image (< 4.5.6)",
                        "detail": f"Image '{img}' is vulnerable, prerelease, or unpinned; CVE-2026-114087 requires >= 4.5.6.",
                        "remediation": "Pin Trigger.dev webapp and worker images to stable >= 4.5.6.",
                        "line": lineno,
                    })

        # TRG-006: Exposed datastore ports (scoped to ports: blocks)
        if in_ports:
            m_port = re.search(r"['\"]?(?:0\.0\.0\.0:)?(\d+):(5432|6379|8123|9000)['\"]?", s)
            if m_port and "127.0.0.1:" not in s and "::1" not in s:
                findings.append({
                    "rule_id": "TRG-006",
                    "severity": "MEDIUM",
                    "cve": "CVE-2026-114087",
                    "title": f"Datastore port {m_port.group(2)} bound on all interfaces",
                    "detail": f"Port mapping '{m_port.group(0)}' exposes backend datastore beyond localhost.",
                    "remediation": "Bind datastore ports to 127.0.0.1 or remove host port publishing.",
                    "line": lineno,
                })

        # Parse env entries (preserve all occurrences so later services cannot mask earlier weak secrets)
        item = s[2:].strip() if s.startswith("- ") else s
        if "=" in item and not item.startswith(("image:", "ports:")):
            k, v = item.split("=", 1)
            k = k.strip().strip("'\"")
            v = v.strip()
            if len(v) >= 2 and v[0] in ("'", '"') and v[-1] == v[0]:
                v = v[1:-1]
            if re.fullmatch(r"[A-Z][A-Z0-9_]*", k):
                env_entries.append((lineno, k, v))
        elif ":" in item and not item.startswith(("http:", "https:", "ports:", "image:", "services:")):
            k, v = item.split(":", 1)
            k = k.strip()
            if re.fullmatch(r"[A-Z][A-Z0-9_]*", k):
                v = v.strip().strip("'\"")
                env_entries.append((lineno, k, v))

    for ln, k, val in env_entries:
        if k == "MAGIC_LINK_SECRET":
            has_magic_secret = True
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
        elif k == "WHITELISTED_EMAILS" and val.strip():
            has_whitelist = True
        elif k in ("POSTGRES_PASSWORD", "CLICKHOUSE_PASSWORD", "REDIS_PASSWORD"):
            if val.lower() in WEAK_DB_PASSWORDS or len(val) < 16:
                findings.append({
                    "rule_id": "TRG-004",
                    "severity": "HIGH",
                    "cve": "CVE-2026-114087",
                    "title": f"Weak or default backend credential in {k}",
                    "detail": f"{k} uses a default or short password accessible from runner containers.",
                    "remediation": f"Rotate {k} to a unique >= 16-character secret.",
                    "line": ln,
                })
        elif k == "REDIS_URL":
            parsed = urlparse(val)
            if parsed.scheme in ("redis", "rediss") and not parsed.password:
                findings.append({
                    "rule_id": "TRG-005",
                    "severity": "HIGH",
                    "cve": "CVE-2026-114087",
                    "title": "Unauthenticated REDIS_URL configured",
                    "detail": "REDIS_URL lacks a password in the authority section.",
                    "remediation": "Enable Redis requirepass and authenticate via rediss://:password@host:6379.",
                    "line": ln,
                })

    if not has_magic_secret:
        findings.append({
            "rule_id": "TRG-002",
            "severity": "CRITICAL",
            "cve": "CVE-2026-114087",
            "title": "Missing MAGIC_LINK_SECRET configuration",
            "detail": "MAGIC_LINK_SECRET is not explicitly set; deployment may fall back to insecure defaults.",
            "remediation": "Explicitly configure a >= 32-byte random MAGIC_LINK_SECRET.",
            "line": 1,
        })
    if not has_whitelist:
        findings.append({
            "rule_id": "TRG-003",
            "severity": "HIGH",
            "cve": "CVE-2026-114087",
            "title": "WHITELISTED_EMAILS unset allows arbitrary account creation",
            "detail": "Without WHITELISTED_EMAILS, unauthorized sign-ins auto-provision accounts.",
            "remediation": "Set WHITELISTED_EMAILS to an explicit regex/list of authorized emails.",
            "line": 1,
        })

    return findings


def build_sarif(tool_name: str, tool_version: str, info_uri: str, findings: list, target: str) -> dict:
    rules = []
    rule_idx = {}
    results = []
    sev_map = {"CRITICAL": ("error", "9.5"), "HIGH": ("error", "7.8"), "MEDIUM": ("warning", "5.3"), "LOW": ("note", "3.1")}
    norm_uri = target if "://" in target else os.path.basename(target)
    for f in findings:
        rid = f["rule_id"]
        level, sec_score = sev_map.get(f["severity"], ("warning", "5.0"))
        if rid not in rule_idx:
            rule_idx[rid] = len(rules)
            rules.append({
                "id": rid,
                "name": rid,
                "shortDescription": {"text": f["title"]},
                "fullDescription": {"text": f["detail"]},
                "defaultConfiguration": {"level": level},
                "help": {"text": f["remediation"]},
                "properties": {"severity": f["severity"], "security-severity": sec_score, "cve": f.get("cve", "")},
            })
        results.append({
            "ruleId": rid,
            "ruleIndex": rule_idx[rid],
            "level": level,
            "message": {"text": f["detail"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": norm_uri},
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


def run_cli(audit_fn, tool_name: str, tool_version: str, info_uri: str, desc: str, argv=None) -> int:
    ap = argparse.ArgumentParser(description=desc)
    ap.add_argument("target")
    grp = ap.add_mutually_exclusive_group()
    grp.add_argument("--sarif", action="store_true", help="Output SARIF 2.1.0 JSON")
    grp.add_argument("--json", action="store_true", help="Output structured JSON")
    args = ap.parse_args(argv)
    try:
        with open(args.target, encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error reading '{args.target}': {exc}", file=sys.stderr)
        return 1
    try:
        findings = audit_fn(text)
    except ValueError as exc:
        print(f"Error parsing '{args.target}': {exc}", file=sys.stderr)
        return 1
    if args.sarif:
        print(json.dumps(build_sarif(tool_name, tool_version, info_uri, findings, args.target), indent=2))
    elif args.json:
        print(json.dumps({"tool": tool_name, "target": args.target, "findings": findings}, indent=2))
    else:
        for item in findings:
            print(f"[{item['severity']}] {item['rule_id']} (L{item['line']}): {item['title']} - {item['detail']}")
        print(f"Total findings: {len(findings)}")
    return 2 if findings else 0


def main(argv=None) -> int:
    return run_cli(audit_config, TOOL_NAME, TOOL_VERSION, INFO_URI,
                   "Audit Trigger.dev Docker Compose / .env for CVE-2026-114087.", argv)


if __name__ == "__main__":
    sys.exit(main())
