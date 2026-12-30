#!/usr/bin/env python3
"""Offline defensive GitLab Omnibus gitlab.rb security auditor (V2)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


def _strip_ruby_comments(text: str) -> list[tuple[int, str]]:
    out = []
    in_block = False
    for idx, raw in enumerate(text.splitlines(), start=1):
        s = raw.strip()
        if s.startswith("=begin"):
            in_block = True
            continue
        if s.startswith("=end"):
            in_block = False
            continue
        if in_block or not s or s.startswith("#"):
            continue
        buf = []
        quote = None
        for ch in raw:
            if ch in ("'", '"') and quote is None:
                quote = ch
            elif ch == quote:
                quote = None
            elif ch == "#" and quote is None:
                break
            buf.append(ch)
        cleaned = "".join(buf).strip()
        if cleaned:
            out.append((idx, cleaned))
    return out


def audit_gitlab_rb(text: str) -> list[dict]:
    findings: list[dict] = []
    for idx, line in _strip_ruby_comments(text):
        if re.match(r"^external_url\s*(?:\(\s*|=\s*)?['\"]http://", line, re.I):
            findings.append({"id": "GL-TLS-001", "severity": "HIGH", "line": idx, "message": "external_url uses plaintext http://."})
        if re.search(r"allow_local_requests_from_web_hooks_and_services['\"]\s*\]\s*=\s*true\b", line, re.I):
            findings.append({"id": "GL-SSRF-001", "severity": "CRITICAL", "line": idx, "message": "Outbound local requests from webhooks/services enabled (SSRF risk)."})
        if re.search(r"nginx\s*\[\s*['\"]redirect_http_to_https['\"]\s*\]\s*=\s*false\b", line, re.I):
            findings.append({"id": "GL-TLS-002", "severity": "MEDIUM", "line": idx, "message": "nginx redirect_http_to_https is disabled."})
        m = re.search(r"nginx\s*\[\s*['\"]ssl_protocols['\"]\s*\]\s*=\s*['\"]([^'\"]+)['\"]", line, re.I)
        if m:
            toks = {t.upper() for t in re.split(r"[\s,;]+", m.group(1)) if t}
            if toks & {"SSLV2", "SSLV3", "TLSV1", "TLSV1.1"}:
                findings.append({"id": "GL-TLS-003", "severity": "HIGH", "line": idx, "message": f"Deprecated TLS protocol configured: {m.group(1)}"})
        if re.search(r"prometheus\s*\[\s*['\"]listen_address['\"]\s*\]\s*=\s*['\"](?:0\.0\.0\.0|\*)?:\d+['\"]", line, re.I):
            findings.append({"id": "GL-NET-001", "severity": "MEDIUM", "line": idx, "message": "Prometheus listens on wildcard address instead of 127.0.0.1."})
        if re.search(r"gitlab_runner\s*\[\s*['\"]privileged['\"]\s*\]\s*=\s*true\b", line, re.I):
            findings.append({"id": "GL-RUNNER-001", "severity": "HIGH", "line": idx, "message": "GitLab Runner privileged mode is enabled."})
    return findings


def main() -> None:
    ap = argparse.ArgumentParser(description="Offline GitLab gitlab.rb security auditor")
    ap.add_argument("config", help="Path to gitlab.rb")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    ap.add_argument("--fail-on", choices=("LOW", "MEDIUM", "HIGH", "CRITICAL"), default=None)
    args = ap.parse_args()
    try:
        text = Path(args.config).read_text(encoding="utf-8")
    except OSError as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        sys.exit(2)
    findings = audit_gitlab_rb(text)
    if args.format == "json":
        print(json.dumps({"findings": findings}, indent=2))
    elif args.format == "sarif":
        sarif = {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "gitlab-rb-auditor"}}, "results": [
            {"ruleId": f["id"], "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
             "message": {"text": f["message"]}} for f in findings]}]}
        print(json.dumps(sarif, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']} (line {f['line']}): {f['message']}")
    if args.fail_on and any(RANK[f["severity"]] >= RANK[args.fail_on] for f in findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
