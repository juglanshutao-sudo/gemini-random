"""SonarQube sonar.properties Security Auditor (forceAuthentication, JDBC/LDAP creds, JWT secret, web.host)."""
from __future__ import annotations

import argparse
import ipaddress
import json
from pathlib import Path


def to_sarif(tool_name: str, findings: list[dict], target_path: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [
            {
                "tool": {"driver": {"name": tool_name, "version": "1.0.0"}},
                "results": [
                    {
                        "ruleId": f["rule_id"],
                        "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
                        "message": {"text": f["message"]},
                        "locations": [
                            {
                                "physicalLocation": {
                                    "artifactLocation": {"uri": target_path},
                                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                                }
                            }
                        ],
                    }
                    for f in findings
                ],
            }
        ],
    }



def _parse_properties(text: str) -> dict[str, tuple[str, int]]:
    props: dict[str, tuple[str, int]] = {}
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("!"):
            continue
        if "=" in line:
            k, v = line.split("=", 1)
        elif ":" in line:
            k, v = line.split(":", 1)
        else:
            continue
        props[k.strip()] = (v.strip(), idx)
    return props


def audit_sonar_properties(text: str) -> list[dict]:
    props = _parse_properties(text)
    findings: list[dict] = []

    fa, ln = props.get("sonar.forceAuthentication", ("true", 1))
    if fa.lower() == "false":
        findings.append({"rule_id": "SONAR-AUTH-001", "severity": "CRITICAL", "line": ln,
                          "message": "sonar.forceAuthentication=false allows anonymous browsing of source code and issues."})

    jwt, ln = props.get("sonar.auth.jwtBase64Hs256Secret", ("", 1))
    if not jwt or len(jwt) < 32:
        findings.append({"rule_id": "SONAR-CRYPTO-001", "severity": "HIGH", "line": ln,
                          "message": "sonar.auth.jwtBase64Hs256Secret is missing or too short (<32 chars)."})

    for key, rid in [("sonar.jdbc.password", "SONAR-CRED-001"), ("ldap.bindPassword", "SONAR-CRED-002")]:
        if key in props:
            val, lno = props[key]
            if val and not val.startswith("${"):
                findings.append({"rule_id": rid, "severity": "HIGH", "line": lno,
                                  "message": f"Plaintext credential hardcoded in {key} (use encrypted {{aes-gcm}} or env injection)."})

    if "sonar.web.host" in props:
        host, lno = props["sonar.web.host"]
        try:
            if ipaddress.ip_address(host.strip("[]")).is_unspecified:
                findings.append({"rule_id": "SONAR-NET-001", "severity": "MEDIUM", "line": lno,
                                  "message": f"sonar.web.host={host} binds SonarQube directly on all interfaces instead of 127.0.0.1 behind TLS proxy."})
        except ValueError:
            pass

    base_url, lno = props.get("sonar.core.serverBaseURL", ("", 1))
    if base_url.startswith("http://"):
        findings.append({"rule_id": "SONAR-TLS-001", "severity": "HIGH", "line": lno,
                          "message": "sonar.core.serverBaseURL uses plaintext http:// instead of https://."})

    return findings


def main():
    ap = argparse.ArgumentParser(description="SonarQube sonar.properties Security Auditor")
    ap.add_argument("file")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    args = ap.parse_args()
    findings = audit_sonar_properties(Path(args.file).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("sonarqube-security-auditor", findings, args.file), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']}: {f['message']}")


if __name__ == "__main__":
    main()
