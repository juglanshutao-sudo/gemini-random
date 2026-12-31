"""CLI entry point for calibre-web-security-auditor."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from .auditor import audit_directory
from .engine import to_sarif, should_fail


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Calibre-Web offline security auditor (CVE-2026-162114 & CVE-2026-7713)")
    parser.add_argument("target", type=Path, help="Deployment directory to audit")
    parser.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    parser.add_argument("--fail-on", choices=("none", "low", "medium", "high", "critical"), default="high")
    args = parser.parse_args(argv)
    findings = audit_directory(args.target)
    if args.format == "sarif":
        print(json.dumps(to_sarif("calibre-web-security-auditor", findings), indent=2))
    elif args.format == "json":
        print(json.dumps([f.__dict__ for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity.upper()}] {f.rule_id} {f.file}:{f.line} - {f.title} ({f.evidence})")
        if not findings:
            print("OK: 0 findings.")
    return 1 if should_fail(findings, args.fail_on) else 0


if __name__ == "__main__":
    sys.exit(main())
