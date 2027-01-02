import argparse, json, sys
from src.engine import findings_to_json, to_sarif, should_fail
from src.rules import audit_directory


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mediawiki-auditor", description="Offline Docker Compose & .env security auditor.")
    ap.add_argument("target_dir", help="Directory containing compose.yaml / docker-compose.yml and .env")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    ap.add_argument("--fail-on", choices=["INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"], default=None)
    args = ap.parse_args(argv)
    findings = audit_directory(args.target_dir)
    if args.format == "json":
        print(findings_to_json(findings))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("mediawiki-auditor", findings), ensure_ascii=False, indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} {f.file}:{f.line} - {f.title}: {f.message}")
        if not findings:
            print("No security findings.")
    sys.exit(1 if should_fail(findings, args.fail_on) else 0)


if __name__ == "__main__":
    main()
