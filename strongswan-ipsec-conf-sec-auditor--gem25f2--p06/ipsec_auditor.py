#!/usr/bin/env python3
"""
strongSwan ipsec.conf Security Auditor.
Audits legacy strongSwan ipsec.conf files for IKEv1/Aggressive mode, weak ciphers/hashes/DH groups,
PSK authentication, missing Dead Peer Detection (DPD), and missing strict cipher suffix '!'.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    section: str
    line: int
    key: str
    message: str
    remediation: str


WEAK_CIPHER_RE = re.compile(r"(^|[-,\s])(des|3des|rc4|null|blowfish|cast128)([-!,\s]|$)", re.IGNORECASE)
WEAK_HASH_RE = re.compile(r"(^|[-,\s])(md5|sha1|sha1_96|sha1_160)([-!,\s]|$)", re.IGNORECASE)
WEAK_DH_RE = re.compile(r"(^|[-,\s])(modp768|modp1024|modp1536|ecp192)([-!,\s]|$)", re.IGNORECASE)


def strip_comment(raw_line: str) -> str:
    in_single = False
    in_double = False
    out = []
    for ch in raw_line:
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            break
        out.append(ch)
    return "".join(out).rstrip()


def unquote(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    return val


def parse_ipsec_conf(content: str) -> List[Tuple[str, int, Dict[str, Tuple[int, str]]]]:
    """Return list of (section_name, start_line, {key_lower: (line_no, value)})."""
    sections: List[Tuple[str, int, Dict[str, Tuple[int, str]]]] = []
    current_name = "global"
    current_line = 1
    current_kv: Dict[str, Tuple[int, str]] = {}

    for idx, raw in enumerate(content.splitlines(), start=1):
        cleaned = strip_comment(raw)
        if not cleaned.strip():
            continue
        stripped = cleaned.strip()
        if (not raw[0].isspace()) or (stripped.lower().startswith(("conn ", "ca ", "config ")) and "=" not in stripped):
            if current_kv or current_name != "global":
                sections.append((current_name, current_line, current_kv))
            current_name = cleaned.strip()
            current_line = idx
            current_kv = {}
        else:
            if "=" in cleaned:
                k, v = cleaned.strip().split("=", 1)
                current_kv[k.strip().lower()] = (idx, unquote(v.strip()))
    if current_kv or current_name != "global":
        sections.append((current_name, current_line, current_kv))
    return sections


def audit_ipsec_conf(content: str) -> Dict[str, object]:
    sections = parse_ipsec_conf(content)
    findings: List[Finding] = []

    default_kv: Dict[str, Tuple[int, str]] = {}
    for sec_name, _, kv in sections:
        if sec_name.lower() == "conn %default":
            default_kv.update(kv)

    conn_count = 0
    for sec_name, sec_line, kv in sections:
        if not sec_name.lower().startswith("conn "):
            continue
        is_default = sec_name.lower() == "conn %default"
        if not is_default:
            conn_count += 1

        effective = dict(default_kv)
        effective.update(kv)

        # Check explicit keys in this section (and inherited for non-default conns)
        # 1. IKEv1 usage
        if "keyexchange" in kv:
            ln, val = kv["keyexchange"]
            if val.lower() in ("ikev1", "ike"):
                findings.append(
                    Finding(
                        rule_id="IPSEC-001",
                        severity="CRITICAL",
                        section=sec_name,
                        line=ln,
                        key="keyexchange",
                        message=f"Deprecated keyexchange='{val}' allows legacy IKEv1 negotiation.",
                        remediation="Enforce 'keyexchange=ikev2' (RFC 7296).",
                    )
                )

        # 2. Aggressive mode
        if "aggressive" in kv:
            ln, val = kv["aggressive"]
            if val.lower() in ("yes", "true", "1"):
                findings.append(
                    Finding(
                        rule_id="IPSEC-002",
                        severity="CRITICAL",
                        section=sec_name,
                        line=ln,
                        key="aggressive",
                        message="IKEv1 Aggressive Mode ('aggressive=yes') exposes PSK hash to offline brute-force.",
                        remediation="Remove 'aggressive=yes' and migrate to IKEv2.",
                    )
                )

        # 3-5. Weak ciphers, hashes, DH groups, and missing strict '!' on ike/esp
        for proposal_key in ("ike", "esp"):
            if proposal_key not in kv:
                continue
            ln, val = kv[proposal_key]
            if WEAK_CIPHER_RE.search(val):
                findings.append(
                    Finding(
                        rule_id="IPSEC-003",
                        severity="CRITICAL",
                        section=sec_name,
                        line=ln,
                        key=proposal_key,
                        message=f"Weak/broken cipher in {proposal_key}='{val}' (DES/3DES/RC4/NULL/Blowfish).",
                        remediation="Use AEAD ciphers such as aes256gcm16-prfsha384-ecp384! or aes256-sha256-modp2048!.",
                    )
                )
            if WEAK_HASH_RE.search(val):
                findings.append(
                    Finding(
                        rule_id="IPSEC-004",
                        severity="HIGH",
                        section=sec_name,
                        line=ln,
                        key=proposal_key,
                        message=f"Deprecated integrity/PRF hash (MD5/SHA1) in {proposal_key}='{val}'.",
                        remediation="Replace MD5/SHA1 with SHA-256/SHA-384 or AEAD GCM/ChaCha20-Poly1305.",
                    )
                )
            if WEAK_DH_RE.search(val):
                findings.append(
                    Finding(
                        rule_id="IPSEC-005",
                        severity="HIGH",
                        section=sec_name,
                        line=ln,
                        key=proposal_key,
                        message=f"Weak Diffie-Hellman group (<=1536-bit MODP / ECP192) in {proposal_key}='{val}'.",
                        remediation="Use modp2048, modp3072, ecp256, ecp384, or curve25519.",
                    )
                )
            if not val.rstrip().endswith("!"):
                findings.append(
                    Finding(
                        rule_id="IPSEC-006",
                        severity="MEDIUM",
                        section=sec_name,
                        line=ln,
                        key=proposal_key,
                        message=f"Proposal {proposal_key}='{val}' lacks strict '!' suffix, permitting fallback to default weak suites.",
                        remediation=f"Append '!' to {proposal_key} (e.g., {val}!) to disable fallback proposals.",
                    )
                )

        # 6. Pre-Shared Key (authby=secret / leftauth=psk)
        for auth_key in ("authby", "leftauth", "rightauth", "leftauth2", "rightauth2"):
            if auth_key in kv:
                ln, val = kv[auth_key]
                if val.lower() in ("secret", "psk"):
                    findings.append(
                        Finding(
                            rule_id="IPSEC-007",
                            severity="HIGH",
                            section=sec_name,
                            line=ln,
                            key=auth_key,
                            message=f"Pre-Shared Key authentication ({auth_key}={val}) is vulnerable to key reuse and weak secret guessing.",
                            remediation="Use mutual X.509 certificate authentication (leftauth=pubkey, rightauth=pubkey).",
                        )
                    )

        # 7. Missing DPD action on concrete connections
        if not is_default and "dpdaction" not in effective:
            findings.append(
                Finding(
                    rule_id="IPSEC-008",
                    severity="LOW",
                    section=sec_name,
                    line=sec_line,
                    key="dpdaction",
                    message=f"Connection '{sec_name}' has no dpdaction configured; stale SAs may linger indefinitely.",
                    remediation="Configure 'dpdaction=clear' or 'dpdaction=restart' with 'dpddelay=30s'.",
                )
            )

    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1

    return {
        "connections_audited": conn_count,
        "finding_count": len(findings),
        "severity_counts": counts,
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> int:
    vulnerable = """
    conn legacy-vpn
        keyexchange=ikev1
        aggressive=yes
        ike=3des-sha1-modp1024
        esp=des-md5
        authby=secret
    """
    res_v = audit_ipsec_conf(vulnerable)
    ids = {f["rule_id"] for f in res_v["findings"]}
    expected = {f"IPSEC-00{i}" for i in range(1, 9)}
    assert expected == ids, f"Expected {expected}, got {ids}"

    hardened = """
    conn %default
        keyexchange=ikev2
        ike=aes256gcm16-prfsha384-ecp384!
        esp=aes256gcm16-ecp384!
        leftauth=pubkey
        rightauth=pubkey
        dpdaction=clear
        dpddelay=30s

    conn corp-gw
        left=%defaultroute
        right=203.0.113.10
        auto=start
    """
    res_h = audit_ipsec_conf(hardened)
    assert res_h["finding_count"] == 0, f"Hardened ipsec.conf failed: {res_h['findings']}"

    print("[PASS] ipsec_auditor self-test passed (all 8 rules + hardened %default inheritance verified).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit strongSwan ipsec.conf for weak IPsec/IKE configurations.")
    parser.add_argument("file", nargs="?", help="Path to ipsec.conf")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification tests")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.file:
        parser.error("Provide an ipsec.conf path or pass --self-test.")

    report = audit_ipsec_conf(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Audited {args.file}: {report['finding_count']} finding(s) across {report['connections_audited']} connection(s).")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['section']} line {f['line']}, {f['key']}): {f['message']}")
            print(f"    Fix: {f['remediation']}")
    return 1 if report["severity_counts"]["CRITICAL"] > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
