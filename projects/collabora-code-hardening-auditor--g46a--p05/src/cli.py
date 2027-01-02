"""CLI entry point for collabora-code-auditor."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from src.engine import findings_to_json, should_fail, to_sarif
from src.rules import audit_directory

TOOL_NAME = "collabora-code-auditor"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog=TOOL_NAME, description="Offline Collabora Online Built-in CODE Server hardening & CVE-2026-110447 auditor")
    ap.add_argument("target", help="Directory containing configuration files")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    ap.add_argument("--fail-on", choices=("CRITICAL", "HIGH", "MEDIUM", "LOW", "NONE"), default="HIGH")
    args = ap.parse_args(argv)
    target = Path(args.target)
    if not target.exists():
        print(f"error: target does not exist: {target}", file=sys.stderr)
        return 1
    findings = audit_directory(target)
    if args.format == "json":
        print(findings_to_json(findings))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(TOOL_NAME, findings), indent=2))
    else:
        print("\n".join(f"[{f.severity}] {f.rule_id} {f.file}:{f.line} - {f.message}" for f in findings) if findings else "OK: no security findings.")
    return 2 if should_fail(findings, args.fail_on) else 0


if __name__ == "__main__":
    raise SystemExit(main())
