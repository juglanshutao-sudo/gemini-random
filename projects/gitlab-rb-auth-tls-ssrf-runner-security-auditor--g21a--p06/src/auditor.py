"""GitLab Omnibus gitlab.rb Security Auditor CLI (Text/JSON/SARIF 2.1.0)."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def to_sarif(tool_name: str, findings: list[dict], target: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0"}},
            "results": [
                {
                    "ruleId": f["rule_id"],
                    "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
                    "message": {"text": f["message"]},
                    "locations": [{"physicalLocation": {"artifactLocation": {"uri": target}, "region": {"startLine": max(1, int(f.get("line", 1)))}}}],
                }
                for f in findings
            ],
        }],
    }


def audit_gitlab_rb(text: str) -> list[dict]:
    findings: list[dict] = []
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if re.search(r"""^external_url\s+['"]http://""", line):
            findings.append({"rule_id": "GL-TLS-001", "severity": "HIGH", "line": idx,
                             "message": "external_url uses plaintext http:// instead of https://."})
        if re.search(r"""nginx\[['"]redirect_http_to_https['"]\]\s*=\s*false""", line):
            findings.append({"rule_id": "GL-TLS-002", "severity": "MEDIUM", "line": idx,
                             "message": "nginx['redirect_http_to_https'] = false leaves HTTP traffic unredirected."})
        m_ssl = re.search(r"""nginx\[['"]ssl_protocols['"]\]\s*=\s*['"]([^'"]+)['"]""", line)
        if m_ssl and any(t.lower() in ("sslv2", "sslv3", "tlsv1", "tlsv1.0", "tlsv1.1") for t in m_ssl.group(1).split()):
            findings.append({"rule_id": "GL-TLS-003", "severity": "HIGH", "line": idx,
                             "message": f"nginx['ssl_protocols'] enables deprecated protocol ({m_ssl.group(1)})."})
        if re.search(r"""gitlab_rails\[['"]allow_local_requests_from_web_hooks_and_services['"]\]\s*=\s*true""", line):
            findings.append({"rule_id": "GL-SSRF-001", "severity": "CRITICAL", "line": idx,
                             "message": "allow_local_requests_from_web_hooks_and_services = true enables webhook SSRF to internal networks."})
        if re.search(r"""gitlab_rails\[['"]gitlab_signup_enabled['"]\]\s*=\s*true""", line):
            findings.append({"rule_id": "GL-AUTH-001", "severity": "HIGH", "line": idx,
                             "message": "gitlab_signup_enabled = true allows unrestricted public account registration."})
        if re.search(r"""prometheus\[['"]listen_address['"]\]\s*=\s*['"](0\.0\.0\.0|\[::\]):""", line):
            findings.append({"rule_id": "GL-NET-001", "severity": "MEDIUM", "line": idx,
                             "message": "prometheus['listen_address'] binds wildcard interface, exposing internal metrics."})
    return findings


def main():
    ap = argparse.ArgumentParser(description="GitLab Omnibus gitlab.rb Security Auditor")
    ap.add_argument("path")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    args = ap.parse_args()
    findings = audit_gitlab_rb(Path(args.path).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("gitlab-rb-auditor", findings, args.path), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")


if __name__ == "__main__":
    main()
