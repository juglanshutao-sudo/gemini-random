"""CLI entrypoint for changedetection-security-auditor."""
from __future__ import annotations
import argparse
import json
import sys
from dataclasses import asdict
from .engine import exit_code_for_findings, to_sarif
from .rules import audit_path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="changedetection-security-auditor", description="Offline security config auditor for changedetection.io (CVE-2026-71204 / CVE-2026-27645)")
    ap.add_argument("target", help="Path to deployment directory or config file")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    ap.add_argument("--fail-on", choices=["INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"], default="HIGH")
    args = ap.parse_args(argv)

    findings = audit_path(args.target)
    if args.format == "json":
        print(json.dumps([asdict(f) for f in findings], indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("changedetection-security-auditor", "1.0.0", findings), indent=2))
    else:
        if not findings:
            print("[OK] No findings detected.")
        for f in findings:
            cve_tag = f" [{f.cve}]" if f.cve else ""
            print(f"[{f.severity}] {f.rule_id}{cve_tag} {f.file}:{f.line} - {f.title}")
            print(f"    Evidence: {f.evidence}")
            print(f"    Fix: {f.remediation}")
    return exit_code_for_findings(findings, args.fail_on)


if __name__ == "__main__":
    sys.exit(main())
