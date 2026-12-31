import argparse, json, sys
from pathlib import Path
from src.engine import compute_exit_code, render_text, to_sarif
from src.rules import TOOL_NAME, audit_directory

def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog=TOOL_NAME, description=f"Offline security auditor: {TOOL_NAME}")
    p.add_argument("target", help="Directory containing docker-compose.yml / .env / app configs")
    p.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    p.add_argument("--fail-on", choices=["low", "medium", "high", "critical"], default=None)
    args = p.parse_args(argv)
    findings = audit_directory(Path(args.target))
    if args.format == "json":
        print(json.dumps([f.__dict__ for f in findings], indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(TOOL_NAME, findings), indent=2))
    else:
        print(render_text(TOOL_NAME, findings))
    return compute_exit_code(findings, args.fail_on)

if __name__ == "__main__":
    sys.exit(main())
