#!/usr/bin/env python3
"""Exim4 MTA exim4.conf Security Hardening Auditor CLI (V3 hardened)."""
import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from typing import Dict, List, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str
    remediation: str


def strip_comment(line: str) -> str:
    return line.split("#", 1)[0]


def parse_exim_main(text: str) -> Tuple[Dict[str, Tuple[str, int]], Dict[str, Tuple[str, int]]]:
    """Parse main section with backslash line continuations and inline # comment stripping."""
    directives: Dict[str, Tuple[str, int]] = {}
    lists: Dict[str, Tuple[str, int]] = {}
    logical_lines: List[Tuple[str, int]] = []

    buf = ""
    start_ln = 0
    for lineno, raw in enumerate(text.splitlines(), 1):
        cleaned = strip_comment(raw).rstrip()
        if not cleaned.strip():
            if buf:
                logical_lines.append((buf.strip(), start_ln))
                buf = ""
            continue
        if not buf:
            start_ln = lineno
        if cleaned.endswith("\\"):
            buf += cleaned[:-1].rstrip() + " "
        else:
            buf += cleaned.strip()
            logical_lines.append((buf.strip(), start_ln))
            buf = ""
    if buf:
        logical_lines.append((buf.strip(), start_ln))

    for line, ln in logical_lines:
        if re.match(r"^begin\s+\w+", line, re.I):
            break
        m_list = re.match(r"^(hostlist|domainlist|addresslist)\s+(\w+)\s*=\s*(.*)$", line, re.I)
        if m_list:
            lists[m_list.group(2).lower()] = (m_list.group(3).strip(), ln)
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            directives[k.strip().lower()] = (v.strip(), ln)
    return directives, lists


def audit_exim4(text: str) -> List[Finding]:
    directives, lists = parse_exim_main(text)
    findings: List[Finding] = []

    if "relay_from_hosts" in lists:
        val, ln = lists["relay_from_hosts"]
        tokens = [t.strip() for t in val.split(":") if t.strip()]
        if any(t in ("*", "0.0.0.0/0", "::/0") for t in tokens):
            findings.append(Finding("EXM-001", "CRITICAL", ln, f"Open mail relay configured in hostlist relay_from_hosts = {val}.", "Restrict relay_from_hosts to localhost/trusted internal CIDRs."))

    tls_adv, ln_ta = directives.get("tls_advertise_hosts", ("", 0))
    if not tls_adv:
        findings.append(Finding("EXM-002", "CRITICAL", ln_ta, "STARTTLS is not advertised (tls_advertise_hosts missing or empty).", "Set tls_advertise_hosts = * and configure tls_certificate/tls_privatekey."))

    if "tls_require_ciphers" in directives:
        cval, ln_c = directives["tls_require_ciphers"]
        if re.search(r"(^|:|\+)(SSLv2|SSLv3|RC4|MD5|DES|3DES|NULL|EXPORT|aNULL)\b", cval, re.I):
            findings.append(Finding("EXM-003", "HIGH", ln_c, f"Weak cipher or protocol enabled in tls_require_ciphers = {cval}.", "Enforce modern TLS 1.2+ AEAD ciphers."))

    if "openssl_options" in directives:
        oval, ln_o = directives["openssl_options"]
        flags = oval.lower().split()
        disabled = {f[1:] for f in flags if f.startswith("+")}
        removed = {f[1:] for f in flags if f.startswith("-")}
        effective = disabled - removed
        if not {"no_sslv2", "no_sslv3"}.issubset(effective):
            findings.append(Finding("EXM-003", "MEDIUM", ln_o, f"openssl_options = {oval} does not effectively disable SSLv2 and SSLv3.", "Include +no_sslv2 +no_sslv3 +no_tlsv1 +no_tlsv1_1."))

    if "auth_advertise_hosts" in directives:
        aval, ln_a = directives["auth_advertise_hosts"]
        norm_a = aval.strip()
        if norm_a not in ("", ":"):
            # Require positive TLS guard: def:tls_in_cipher or def:tls_cipher WITHOUT leading '!'
            has_pos_tls_guard = bool(re.search(r"(?<!\!)\bdef:tls_(?:in_)?cipher\b", norm_a))
            if not has_pos_tls_guard:
                findings.append(Finding("EXM-004", "HIGH", ln_a, f"SMTP AUTH advertised without positive TLS condition: auth_advertise_hosts = {aval}.", "Use auth_advertise_hosts = ${if def:tls_in_cipher {*}}"))

    if "keep_environment" in directives:
        kval, ln_k = directives["keep_environment"]
        if "*" in kval:
            findings.append(Finding("EXM-005", "HIGH", ln_k, "Wildcard keep_environment = * preserves untrusted process environment variables.", "Set keep_environment = (empty) or an explicit minimal allowlist."))

    if "smtp_banner" in directives:
        bval, ln_b = directives["smtp_banner"]
        if "$version_number" in bval or "exim" in bval.lower():
            findings.append(Finding("EXM-006", "LOW", ln_b, "smtp_banner discloses Exim software/version details.", "Set smtp_banner = $smtp_active_hostname ESMTP."))

    return findings


def run_self_test() -> None:
    good_conf = """
hostlist relay_from_hosts = 127.0.0.1 : ::1 # : *
tls_advertise_hosts = *
tls_require_ciphers = HIGH:!aNULL:!MD5:!RC4:!3DES
openssl_options = +no_sslv2 +no_sslv3 +no_tlsv1 +no_tlsv1_1
auth_advertise_hosts = ${if def:tls_in_cipher {*}}
keep_environment =
smtp_banner = $smtp_active_hostname ESMTP
begin acl
"""
    assert len(audit_exim4(good_conf)) == 0
    # Adversarial V3 checks from Reviewer #2
    cont_relay = "hostlist relay_from_hosts = 127.0.0.1 : \\\n  *\ntls_advertise_hosts = *\n"
    assert any(f.rule_id == "EXM-001" for f in audit_exim4(cont_relay))
    inv_auth = "tls_advertise_hosts = *\nauth_advertise_hosts = ${if !def:tls_in_cipher {*}}\n"
    assert any(f.rule_id == "EXM-004" for f in audit_exim4(inv_auth))
    neg_ssl = "tls_advertise_hosts = *\nopenssl_options = -no_sslv3\n"
    assert any(f.rule_id == "EXM-003" for f in audit_exim4(neg_ssl))
    commented_tls = "tls_advertise_hosts = # disabled\n"
    assert any(f.rule_id == "EXM-002" for f in audit_exim4(commented_tls))
    print("PASS exim4_auditor V3 self-test: line continuations, inline #, !def:tls_in_cipher & openssl_options verified.")


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit Exim4 configuration for security hardening.")
    ap.add_argument("file", nargs="?", help="Path to exim4.conf")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.file:
        ap.error("Provide an exim4.conf path or --self-test")
    with open(args.file, encoding="utf-8") as fh:
        findings = audit_exim4(fh.read())
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if (args.strict and findings) else 0


if __name__ == "__main__":
    sys.exit(main())
