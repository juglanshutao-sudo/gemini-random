#!/usr/bin/env python3
"""Postfix main.cf & master.cf SMTP/TLS/Relay Security Auditor CLI."""
import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    file: str
    line: int
    parameter: str
    value: str
    remediation: str


def parse_main_cf(text: str) -> Dict[str, Tuple[int, str]]:
    """Parse Postfix main.cf handling comments and multi-line continuations."""
    params: Dict[str, Tuple[int, str]] = {}
    current_key = None
    for idx, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if raw_line[0].isspace() and current_key is not None:
            line_no, prev_val = params[current_key]
            params[current_key] = (line_no, f"{prev_val} {stripped}".strip())
            continue
        if "=" in stripped:
            k, v = stripped.split("=", 1)
            key = k.strip().lower()
            val = v.strip()
            params[key] = (idx, val)
            current_key = key
        else:
            current_key = None
    return params


def audit_main_cf(text: str, filename: str = "main.cf") -> List[Finding]:
    params = parse_main_cf(text)
    findings: List[Finding] = []

    def add(rule_id, severity, title, param, val, line, remediation):
        findings.append(Finding(rule_id, severity, title, filename, line, param, val, remediation))

    # 1. Open relay via mynetworks
    if "mynetworks" in params:
        ln, val = params["mynetworks"]
        if re.search(r"(^|[\s,])(0\.0\.0\.0/0|::/0|\[::\]/0)([\s,]|$)", val):
            add("PFX-001", "CRITICAL", "Open relay via wildcard mynetworks",
                "mynetworks", val, ln, "Restrict mynetworks to loopback (127.0.0.0/8 [::1]/128) and trusted LAN CIDRs.")

    # 2. smtpd_relay_restrictions missing reject_unauth_destination
    if "smtpd_relay_restrictions" in params:
        ln, val = params["smtpd_relay_restrictions"]
        low = val.lower()
        if "reject_unauth_destination" not in low and "defer_unauth_destination" not in low and "reject" not in low:
            add("PFX-002", "CRITICAL", "smtpd_relay_restrictions lacks reject_unauth_destination",
                "smtpd_relay_restrictions", val, ln, "Include reject_unauth_destination in smtpd_relay_restrictions.")
    else:
        add("PFX-002", "HIGH", "smtpd_relay_restrictions not explicitly configured",
            "smtpd_relay_restrictions", "<unset>", 0, "Explicitly set smtpd_relay_restrictions = permit_mynetworks, permit_sasl_authenticated, reject_unauth_destination.")

    # 3. Inbound TLS security level
    ln, val = params.get("smtpd_tls_security_level", (0, "<unset>"))
    if val.lower() in ("none", "<unset>"):
        add("PFX-003", "HIGH", "Inbound SMTP TLS disabled or unset",
            "smtpd_tls_security_level", val, ln, "Set smtpd_tls_security_level = may (or encrypt for submission).")

    # 4. Outbound TLS security level
    ln, val = params.get("smtp_tls_security_level", (0, "<unset>"))
    if val.lower() in ("none", "<unset>"):
        add("PFX-004", "MEDIUM", "Outbound SMTP TLS disabled or unset",
            "smtp_tls_security_level", val, ln, "Set smtp_tls_security_level = dane or may.")

    # 5. Deprecated TLS protocols (SSLv2/SSLv3/TLSv1/TLSv1.1)
    for key in ("smtpd_tls_protocols", "smtpd_tls_mandatory_protocols", "smtp_tls_protocols"):
        if key in params:
            ln, val = params[key]
            low = val.lower()
            if (">=" not in low) and any(bad in low for bad in ("sslv2", "sslv3", "tlsv1", "tlsv1.1")):
                # Check if properly negated
                tokens = [t.strip() for t in re.split(r"[\s,]+", low) if t.strip()]
                bad_allowed = [t for t in tokens if not t.startswith("!") and t in ("sslv2", "sslv3", "tlsv1", "tlsv1.1")]
                if bad_allowed:
                    add("PFX-005", "HIGH", f"Deprecated TLS protocol allowed in {key}",
                        key, val, ln, f"Set {key} = >=TLSv1.2 (or !SSLv2, !SSLv3, !TLSv1, !TLSv1.1).")

    # 6. Weak TLS ciphers
    for key in ("smtpd_tls_ciphers", "smtpd_tls_mandatory_ciphers", "smtp_tls_ciphers"):
        if key in params:
            ln, val = params[key]
            if val.lower() in ("export", "low", "null"):
                add("PFX-006", "HIGH", f"Weak TLS cipher grade in {key}",
                    key, val, ln, f"Set {key} = medium or high.")

    # 7. SASL auth allowed without TLS
    if params.get("smtpd_sasl_auth_enable", (0, "no"))[1].lower() == "yes":
        ln, val = params.get("smtpd_tls_auth_only", (0, "no"))
        if val.lower() != "yes":
            add("PFX-007", "HIGH", "SASL authentication permitted over unencrypted SMTP",
                "smtpd_tls_auth_only", val, ln, "Set smtpd_tls_auth_only = yes so credentials require STARTTLS.")

    # 8. VRFY command enabled
    ln, val = params.get("disable_vrfy_command", (0, "no"))
    if val.lower() != "yes":
        add("PFX-008", "MEDIUM", "SMTP VRFY user enumeration enabled",
            "disable_vrfy_command", val, ln, "Set disable_vrfy_command = yes.")

    # 9. HELO not required
    ln, val = params.get("smtpd_helo_required", (0, "no"))
    if val.lower() != "yes":
        add("PFX-009", "LOW", "SMTP HELO/EHLO greeting not required",
            "smtpd_helo_required", val, ln, "Set smtpd_helo_required = yes.")

    # 10. Open relay via smtpd_recipient_restrictions containing bare permit
    if "smtpd_recipient_restrictions" in params:
        ln, val = params["smtpd_recipient_restrictions"]
        tokens = [t.strip().lower() for t in re.split(r"[\s,]+", val) if t.strip()]
        if "permit" in tokens and "reject_unauth_destination" not in tokens:
            add("PFX-010", "CRITICAL", "smtpd_recipient_restrictions permits all recipients",
                "smtpd_recipient_restrictions", val, ln, "Replace bare permit with reject_unauth_destination.")

    return findings


def to_sarif(findings: List[Finding]) -> dict:
    sev_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": "postfix-security-auditor", "version": "1.0.0"}},
            "results": [{
                "ruleId": f.rule_id,
                "level": sev_map.get(f.severity, "warning"),
                "message": {"text": f"{f.title}: {f.parameter}={f.value}. {f.remediation}"},
                "locations": [{"physicalLocation": {
                    "artifactLocation": {"uri": f.file},
                    "region": {"startLine": max(1, f.line)}
                }}]
            } for f in findings]
        }]
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Audit Postfix main.cf for SMTP/TLS/relay security risks.")
    parser.add_argument("config", help="Path to Postfix main.cf")
    parser.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    parser.add_argument("--fail-on", choices=["CRITICAL", "HIGH", "MEDIUM", "LOW", "NONE"], default="HIGH")
    args = parser.parse_args(argv)

    path = Path(args.config)
    text = path.read_text(encoding="utf-8")
    findings = audit_main_cf(text, str(path))

    if args.format == "json":
        print(json.dumps([asdict(f) for f in findings], indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(findings), indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.file}:{f.line}) {f.title} | {f.parameter}={f.value}")
        if not findings:
            print("OK: No security findings detected.")

    order = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "NONE": 99}
    thresh = order[args.fail_on]
    return 1 if any(order.get(f.severity, 0) >= thresh for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
