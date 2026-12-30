#!/usr/bin/env python3
"""Offline defensive Ollama .env / systemd override security auditor."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


def _parse_ollama_env(text: str) -> dict[str, tuple[str, int]]:
    out = {}
    for idx, line in enumerate(text.splitlines(), start=1):
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("["):
            continue
        m = re.match(r'^Environment\s*=\s*["\']?([^"\']+)["\']?$', s)
        if m:
            s = m.group(1)
        if "=" in s:
            k, v = s.split("=", 1)
            out[k.strip().upper()] = (v.strip().strip("'\""), idx)
    return out


def audit_ollama_config(text: str) -> list[dict]:
    env = _parse_ollama_env(text)
    findings: list[dict] = []
    host, ln = env.get("OLLAMA_HOST", ("", 1))
    if any(w in host for w in ("0.0.0.0", "[::]", "::")):
        findings.append({"id": "OL-NET-001", "severity": "CRITICAL", "line": ln, "message": f"OLLAMA_HOST ({host}) exposes unauthenticated Ollama API to all interfaces."})
    orig, ln = env.get("OLLAMA_ORIGINS", ("", 1))
    if "*" in [t.strip() for t in orig.split(",")]:
        findings.append({"id": "OL-CORS-001", "severity": "HIGH", "line": ln, "message": "OLLAMA_ORIGINS contains wildcard '*' (allows cross-origin LLM abuse)."})
    dbg, ln = env.get("OLLAMA_DEBUG", ("", 1))
    if dbg.lower() in ("1", "true", "yes"):
        findings.append({"id": "OL-DEBUG-001", "severity": "LOW", "line": ln, "message": "OLLAMA_DEBUG is enabled (verbose prompt/model logging)."})
    return findings


def main() -> None:
    ap = argparse.ArgumentParser(description="Offline Ollama config security auditor")
    ap.add_argument("config")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    ap.add_argument("--fail-on", choices=("LOW", "MEDIUM", "HIGH", "CRITICAL"), default=None)
    args = ap.parse_args()
    findings = audit_ollama_config(Path(args.config).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps({"findings": findings}, indent=2))
    elif args.format == "sarif":
        print(json.dumps({"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "ollama-auditor"}}, "results": [{"ruleId": f["id"], "message": {"text": f["message"]}} for f in findings]}]}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']} (line {f['line']}): {f['message']}")
    if args.fail_on and any(RANK[f["severity"]] >= RANK[args.fail_on] for f in findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
