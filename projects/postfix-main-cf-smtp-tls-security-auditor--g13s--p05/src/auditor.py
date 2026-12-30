#!/usr/bin/env python3
"""Postfix main.cf & master.cf SMTP/TLS/Relay Security Auditor CLI (V2)."""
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


TLS_ORDER = {
    "sslv2": 1, "sslv3": 2,
    "tlsv1": 3, "tlsv1.0": 3, "tlsv1_0": 3,
    "tlsv1.1": 4, "tlsv1_1": 4,
    "tlsv1.2": 5, "tlsv1_2": 5,
    "tlsv1.3": 6, "tlsv1_3": 6,
}


def parse_main_cf(text: str) -> Dict[str, Tuple[int, str]]:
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
            val = v.split("#", 1)[0].strip()
            params[key] = (idx, val)
            current_key = key
        else:
            current_key = None
    return params


def parse_master_cf_overrides(text: str) -> List[Tuple[str, int, Dict[str, Tuple[int, str]]]]:
    """Extract per-service -o key=val overrides from Postfix master.cf."""
    services = []
    cur_svc = None
    cur_line = 0
    cur_ov: Dict[str, Tuple[int, str]] = {}
    for idx, raw in enumerate(text.splitlines(), start=1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if not raw[0].isspace():
            if cur_svc and cur_ov:
                services.append((cur_svc, cur_line, cur_ov))
            cur_svc = s.split()[0]
            cur_line = idx
            cur_ov = {}
        else:
            for m in re.finditer(r"-o\s+([A-Za-z0-9_]+)=([^\s#]+)", s):
                cur_ov[m.group(1).lower()] = (idx, m.group(2))
    if cur_svc and cur_ov:
        services.append((cur_svc, cur_line, cur_ov))
    return services


def _has_weak_tls_protocol(val: str) -> bool:
    tokens = [t.strip().lower() for t in re.split(r"[\s,]+", val) if t.strip()]
    for tok in tokens:
        if tok.startswith("!"):
            continue
        if tok.startswith(">="):
            ver = tok[2:].strip()
            if TLS_ORDER.get(ver, 0) < 5:
                return True
        elif tok.startswith("<="):
            ver = tok[2:].strip()
            if TLS_ORDER.get(ver, 99) < 5:
                return True
        elif tok in TLS_ORDER and TLS_ORDER[tok] < 5:
            return True
    return False


def _audit_params(params: Dict[str, Tuple[int, str]], filename: str, check_defaults: bool = True) -> List[Finding]:
    findings: List[Finding] = []

    def add(rule_id, severity, title, param, val, line, remediation):
        findings.append(Finding(rule_id, severity, title, filename, line, param, val, remediation))

    # 1. Open relay via mynetworks or mynetworks_style
    if "mynetworks" in params:
        ln, val = params["mynetworks"]
        if re.search(r"(^|[\s,])(0\.0\.0\.0/0|::/0|\[::\]/0)([\s,]|$)", val):
            add("PFX-001", "CRITICAL", "Open relay via wildcard mynetworks",
                "mynetworks", val, ln, "Restrict mynetworks to loopback (127.0.0.0/8 [::1]/128) and trusted LAN CIDRs.")
    elif check_defaults:
        ln_st, style = params.get("mynetworks_style", (0, "subnet"))
        if style.lower() in ("subnet", "class"):
            add("PFX-001", "MEDIUM", f"mynetworks unset with broad mynetworks_style={style}",
                "mynetworks_style", style, ln_st, "Set mynetworks_style = host or explicit loopback mynetworks.")

    # 2. smtpd_relay_restrictions strict tokenization & ordering
    if "smtpd_relay_restrictions" in params:
        ln, val = params["smtpd_relay_restrictions"]
        tokens = [t.strip().lower() for t in re.split(r"[\s,]+", val) if t.strip()]
        reject_idx = next((i for i, t in enumerate(tokens) if t in ("reject_unauth_destination", "defer_unauth_destination", "reject")), None)
        permit_idx = next((i for i, t in enumerate(tokens) if t == "permit"), None)
        if reject_idx is None:
            add("PFX-002", "CRITICAL", "smtpd_relay_restrictions lacks reject_unauth_destination or bare reject",
                "smtpd_relay_restrictions", val, ln, "Include reject_unauth_destination in smtpd_relay_restrictions.")
        elif permit_idx is not None and permit_idx < reject_idx:
            add("PFX-002", "CRITICAL", "Bare 'permit' precedes reject_unauth_destination (open relay)",
                "smtpd_relay_restrictions", val, ln, "Remove bare 'permit' before reject_unauth_destination.")
    elif check_defaults:
        add("PFX-002", "HIGH", "smtpd_relay_restrictions not explicitly configured",
            "smtpd_relay_restrictions", "<unset>", 0, "Set smtpd_relay_restrictions = permit_mynetworks, permit_sasl_authenticated, reject_unauth_destination.")

    # 3. Inbound TLS
    if "smtpd_tls_security_level" in params or check_defaults:
        ln, val = params.get("smtpd_tls_security_level", (0, "<unset>"))
        if val.lower() in ("none", "<unset>"):
            add("PFX-003", "HIGH", "Inbound SMTP TLS disabled or unset",
                "smtpd_tls_security_level", val, ln, "Set smtpd_tls_security_level = may (or encrypt for submission).")

    # 4. Outbound TLS
    if "smtp_tls_security_level" in params or check_defaults:
        ln, val = params.get("smtp_tls_security_level", (0, "<unset>"))
        if val.lower() in ("none", "<unset>"):
            add("PFX-004", "MEDIUM", "Outbound SMTP TLS disabled or unset",
                "smtp_tls_security_level", val, ln, "Set smtp_tls_security_level = dane or may.")

    # 5. Deprecated TLS protocols (handles >=TLSv1, <=TLSv1.1, tlsv1.0, etc.)
    for key in ("smtpd_tls_protocols", "smtpd_tls_mandatory_protocols", "smtp_tls_protocols", "smtp_tls_mandatory_protocols"):
        if key in params:
            ln, val = params[key]
            if _has_weak_tls_protocol(val):
                add("PFX-005", "HIGH", f"Deprecated TLS protocol allowed in {key}",
                    key, val, ln, f"Set {key} = >=TLSv1.2 (or !SSLv2, !SSLv3, !TLSv1, !TLSv1.1).")

    # 6. Weak TLS ciphers
    for key in ("smtpd_tls_ciphers", "smtpd_tls_mandatory_ciphers", "smtp_tls_ciphers", "smtp_tls_mandatory_ciphers"):
        if key in params:
            ln, val = params[key]
            if val.lower() in ("export", "low", "null"):
                add("PFX-006", "HIGH", f"Weak TLS cipher grade in {key}",
                    key, val, ln, f"Set {key} = medium or high.")

    # 7. SASL auth without TLS
    if params.get("smtpd_sasl_auth_enable", (0, "no"))[1].lower() == "yes":
        ln, val = params.get("smtpd_tls_auth_only", (0, "no"))
        if val.lower() != "yes":
            add("PFX-007", "HIGH", "SASL authentication permitted over unencrypted SMTP",
                "smtpd_tls_auth_only", val, ln, "Set smtpd_tls_auth_only = yes.")

    # 8. VRFY enabled
    if check_defaults or "disable_vrfy_command" in params:
        ln, val = params.get("disable_vrfy_command", (0, "no"))
        if val.lower() != "yes":
            add("PFX-008", "MEDIUM", "SMTP VRFY user enumeration enabled",
                "disable_vrfy_command", val, ln, "Set disable_vrfy_command = yes.")

    # 9. HELO required
    if check_defaults or "smtpd_helo_required" in params:
        ln, val = params.get("smtpd_helo_required", (0, "no"))
        if val.lower() != "yes":
            add("PFX-009", "LOW", "SMTP HELO/EHLO greeting not required",
                "smtpd_helo_required", val, ln, "Set smtpd_helo_required = yes.")

    # 10. smtpd_recipient_restrictions bare permit before reject_unauth_destination
    if "smtpd_recipient_restrictions" in params:
        ln, val = params["smtpd_recipient_restrictions"]
        tokens = [t.strip().lower() for t in re.split(r"[\s,]+", val) if t.strip()]
        p_idx = next((i for i, t in enumerate(tokens) if t == "permit"), None)
        r_idx = next((i for i, t in enumerate(tokens) if t in ("reject_unauth_destination", "reject")), None)
        if p_idx is not None and (r_idx is None or p_idx < r_idx):
            add("PFX-010", "CRITICAL", "smtpd_recipient_restrictions permits recipients before reject",
                "smtpd_recipient_restrictions", val, ln, "Remove bare 'permit' before reject_unauth_destination.")

    return findings


def audit_main_cf(text: str, filename: str = "main.cf", master_cf_text: str | None = None) -> List[Finding]:
    params = parse_main_cf(text)
    findings = _audit_params(params, filename, check_defaults=True)
    if master_cf_text:
        for svc, _ln, overrides in parse_master_cf_overrides(master_cf_text):
            findings.extend(_audit_params(overrides, f"master.cf[{svc}]", check_defaults=False))
    return findings


def to_sarif(findings: List[Finding]) -> dict:
    sev_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": "postfix-security-auditor", "version": "2.0.0"}},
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
    parser = argparse.ArgumentParser(description="Audit Postfix main.cf & master.cf for SMTP/TLS/relay security risks.")
    parser.add_argument("config", help="Path to Postfix main.cf")
    parser.add_argument("--master-cf", help="Optional path to Postfix master.cf")
    parser.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    parser.add_argument("--fail-on", choices=["CRITICAL", "HIGH", "MEDIUM", "LOW", "NONE"], default="HIGH")
    args = parser.parse_args(argv)

    try:
        text = Path(args.config).read_text(encoding="utf-8")
        master_text = Path(args.master_cf).read_text(encoding="utf-8") if args.master_cf else None
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error reading config: {exc}", file=sys.stderr)
        return 2

    findings = audit_main_cf(text, str(args.config), master_cf_text=master_text)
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
    return 1 if any(order.get(f.severity, 0) >= order[args.fail_on] for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
