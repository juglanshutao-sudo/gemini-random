"""CLI entrypoint for offline defensive security auditor."""
from __future__ import annotations
import argparse
import sys
from pathlib import Path
from src.engine import check_fail_on, format_report
from src.rules import TOOL_NAME, audit_directory


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=f"{TOOL_NAME} — Offline Configuration & Compose Security Auditor")
    ap.add_argument("target", type=Path, help="Directory containing .env / docker-compose.yml / app config")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    ap.add_argument("--fail-on", choices=["LOW", "MEDIUM", "HIGH", "CRITICAL"], default=None)
    args = ap.parse_args(argv)
    findings = audit_directory(args.target)
    print(format_report(TOOL_NAME, findings, args.format, args.target))
    return check_fail_on(findings, args.fail_on)


if __name__ == "__main__":
    sys.exit(main())
