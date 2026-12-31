import argparse
import sys
from src.engine import findings_to_json, to_sarif, should_fail
from src.rules import audit_directory
import json


def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline security auditor for Roundcube (CVE-2026-145645 / CVE-2026-145625 / CVE-2026-161547)")
    parser.add_argument("target", help="Directory containing docker-compose.yml / .env")
    parser.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    parser.add_argument("--fail-on", choices=["LOW", "MEDIUM", "HIGH", "CRITICAL"], default=None)
    args = parser.parse_args(argv)
    findings = audit_directory(args.target)
    if args.format == "json":
        print(findings_to_json(findings))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("snipe-it-security-auditor", findings), ensure_ascii=False, indent=2))
    else:
        if not findings:
            print("OK: No security findings detected.")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.file}:{f.line}) {f.title} - {f.message}")
    return 1 if should_fail(findings, args.fail_on) else 0


if __name__ == "__main__":
    sys.exit(main())
