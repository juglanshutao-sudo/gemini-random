"""CLI entrypoint supporting text, json, and sarif output with --fail-on gating."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from .auditor import audit_directory
from .engine import to_sarif, should_fail


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="ownCloud Server Offline Security Config Auditor")
    ap.add_argument("target", help="Directory containing deployment configs (.env, docker-compose.yml, app configs)")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    ap.add_argument("--fail-on", choices=["low", "medium", "high", "critical"], default=None)
    args = ap.parse_args(argv)

    findings = audit_directory(Path(args.target))
    if args.format == "json":
        print(json.dumps([f.to_dict() for f in findings], indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("owncloud-security-auditor", findings), indent=2))
    else:
        if not findings:
            print("PASS: No security findings detected.")
        else:
            for f in findings:
                cve_tag = f" [{f.cve}]" if f.cve else ""
                print(f"[{f.severity.upper()}] {f.rule_id}{cve_tag} {f.file}:{f.line} - {f.title} ({f.evidence})")
    return 1 if should_fail(findings, args.fail_on) else 0


if __name__ == "__main__":
    sys.exit(main())
