import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

try:
    from src.engine import findings_to_json, to_sarif, should_fail
    from src.rules import audit_directory
except ImportError:
    from engine import findings_to_json, to_sarif, should_fail
    from rules import audit_directory


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="xen-orchestra-auditor", description="Offline security config auditor for Xen Orchestra (CVE-2026-133469 CISA KEV)")
    ap.add_argument("target_dir", help="Directory containing Docker Compose / .env / config files")
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    ap.add_argument("--fail-on", choices=["INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL", "NONE"], default="HIGH")
    args = ap.parse_args(argv)
    target = Path(args.target_dir)
    if not target.exists() or not target.is_dir():
        print(f"Error: target directory not found: {target}", file=sys.stderr)
        return 1
    findings = audit_directory(target)
    if args.format == "sarif":
        print(json.dumps(to_sarif("xen-orchestra-auditor", findings), indent=2))
    else:
        print(findings_to_json(findings))
    return 2 if should_fail(findings, args.fail_on) else 0


if __name__ == "__main__":
    sys.exit(main())
