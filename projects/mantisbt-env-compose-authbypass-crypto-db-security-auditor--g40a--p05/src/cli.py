#!/usr/bin/env python3
"""CLI entrypoint for mantisbt-security-auditor."""
import argparse, json, sys
from src.engine import findings_to_json, to_sarif, should_fail
from src.rules import audit_directory


def main():
    ap = argparse.ArgumentParser(prog="mantisbt-auditor", description="Offline Docker Compose/.env security auditor for MantisBT (CVE-2026-47156 < 2.28.4)")
    ap.add_argument("target_dir", help="Directory containing docker-compose.yml and/or .env")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    ap.add_argument("--fail-on", choices=["INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"], default=None)
    args = ap.parse_args()
    findings = audit_directory(args.target_dir)
    if args.format == "json":
        print(findings_to_json(findings))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("mantisbt-security-auditor", findings), indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} {f.file}:{f.line} - {f.title}: {f.message}")
        if not findings:
            print("OK: 0 security findings.")
    if should_fail(findings, args.fail_on):
        sys.exit(2)


if __name__ == "__main__":
    main()
