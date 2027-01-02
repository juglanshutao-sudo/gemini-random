"""SonarQube sonar.properties Security Auditor (V2 — {aes-gcm} FP fix, whitespace delimiter, JDBC URL & LDAP TLS)."""
from __future__ import annotations

import argparse
import ipaddress
import json
import re
from pathlib import Path


def to_sarif(tool_name: str, findings: list[dict], target_path: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [
            {
                "tool": {"driver": {"name": tool_name, "version": "2.0.0"}},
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


AES_ENC_RE = re.compile(r"^\{aes(-gcm)?\}[A-Za-z0-9+/=]{12,}$")
ENV_VAR_RE = re.compile(r"^\$\{[A-Z][A-Z0-9_]*\}$")


def _parse_properties(text: str) -> dict[str, tuple[str, int]]:
    props: dict[str, tuple[str, int]] = {}
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("!"):
            continue
        m = re.match(r"^([^=:\s]+)\s*(?:[=:]|\s+)\s*(.*)$", line)
        if not m:
            continue
        k, v = m.group(1).strip(), m.group(2).strip()
        props[k] = (v, idx)
    return props


def audit_sonar_properties(text: str) -> list[dict]:
    props = _parse_properties(text)
    findings: list[dict] = []

    fa, ln = props.get("sonar.forceAuthentication", ("true", 1))
    if fa.split()[0].lower() == "false":
        findings.append({"rule_id": "SONAR-AUTH-001", "severity": "CRITICAL", "line": ln,
                          "message": "sonar.forceAuthentication=false allows anonymous access."})

    jwt, ln = props.get("sonar.auth.jwtBase64Hs256Secret", ("", 1))
    if not jwt or len(jwt) < 32 or len(set(jwt)) < 8:
        findings.append({"rule_id": "SONAR-CRYPTO-001", "severity": "HIGH", "line": ln,
                          "message": "sonar.auth.jwtBase64Hs256Secret is missing, short, or low-entropy."})

    for key, rid in [("sonar.jdbc.password", "SONAR-CRED-001"), ("ldap.bindPassword", "SONAR-CRED-002")]:
        if key in props:
            val, lno = props[key]
            if val and not AES_ENC_RE.match(val) and not ENV_VAR_RE.match(val):
                findings.append({"rule_id": rid, "severity": "HIGH", "line": lno,
                                  "message": "Plaintext or non-encrypted credential in " + key + " (use {aes-gcm} or ${ENV_VAR})."})

    jdbc_url, lno = props.get("sonar.jdbc.url", ("", 1))
    if re.search(r"(?i)[?&;]password=[^&;\s]+", jdbc_url):
        findings.append({"rule_id": "SONAR-CRED-003", "severity": "HIGH", "line": lno,
                          "message": "Plaintext password embedded directly in sonar.jdbc.url."})

    ldap_url, lno = props.get("ldap.url", ("", 1))
    start_tls, _ = props.get("ldap.StartTLS", ("false", 1))
    if ldap_url.lower().startswith("ldap://") and start_tls.lower() != "true":
        findings.append({"rule_id": "SONAR-LDAP-001", "severity": "HIGH", "line": lno,
                          "message": "ldap.url uses plaintext ldap:// without ldap.StartTLS=true."})

    for hkey in ("sonar.web.host", "sonar.search.host"):
        if hkey in props:
            host_tok = props[hkey][0].split()[0].strip("[]")
            lno = props[hkey][1]
            try:
                ip = ipaddress.ip_address(host_tok)
                mapped = getattr(ip, "ipv4_mapped", None)
                if ip.is_unspecified or (mapped is not None and mapped.is_unspecified):
                    findings.append({"rule_id": "SONAR-NET-001", "severity": "MEDIUM", "line": lno,
                                      "message": f"{hkey}={host_tok} binds on all interfaces instead of 127.0.0.1."})
            except ValueError:
                pass

    base_url, lno = props.get("sonar.core.serverBaseURL", ("", 1))
    if base_url.lower().startswith("http://"):
        findings.append({"rule_id": "SONAR-TLS-001", "severity": "HIGH", "line": lno,
                          "message": "sonar.core.serverBaseURL uses plaintext http://."})

    return findings


def main():
    ap = argparse.ArgumentParser(description="SonarQube sonar.properties Security Auditor V2")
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
