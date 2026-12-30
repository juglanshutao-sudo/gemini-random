#!/usr/bin/env python3
"""Linux systemd-resolved (resolved.conf) DNSSEC / DoT / LLMNR / mDNS Security Auditor (Batch 28 P10, V3)."""
import argparse, json, re, sys
from dataclasses import dataclass, asdict
from typing import Dict, List, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str
    remediation: str


def strip_ws_comment(val: str) -> str:
    """Strip inline comments preceded by whitespace so SNI '#hostname' (e.g. 9.9.9.9#dns.quad9.net) is preserved."""
    return re.split(r"\s+[#;]", val, maxsplit=1)[0].strip()


def audit_resolved(text: str) -> List[Finding]:
    findings: List[Finding] = []
    settings: Dict[str, Tuple[int, str]] = {}
    in_resolve = False

    for ln, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("#") or s.startswith(";"):
            continue
        if s.startswith("[") and s.endswith("]"):
            in_resolve = (s.lower() == "[resolve]")
            continue
        if not in_resolve:
            continue
        m = re.match(r"^([A-Za-z0-9_]+)\s*=\s*(.*)$", s)
        if m:
            val = strip_ws_comment(m.group(2))
            if val.startswith("#") or val.startswith(";"):
                val = ""
            settings[m.group(1).lower()] = (ln, val)

    llmnr = settings.get("llmnr", (1, "yes"))
    if llmnr[1].lower() not in ("no", "false", "0"):
        findings.append(Finding(
            "RES-001", "HIGH", llmnr[0],
            f"LLMNR is enabled or non-disabled ({llmnr[1]}), exposing host to Responder LLMNR poisoning attacks.",
            "Set LLMNR=no under [Resolve] in /etc/systemd/resolved.conf."
        ))

    mdns = settings.get("multicastdns", (1, "yes"))
    if mdns[1].lower() not in ("no", "false", "0"):
        findings.append(Finding(
            "RES-002", "MEDIUM", mdns[0],
            f"MulticastDNS is enabled ({mdns[1]}), risking local LAN mDNS spoofing and hostname disclosure.",
            "Set MulticastDNS=no on servers unless mDNS service discovery is explicitly required."
        ))

    dnssec = settings.get("dnssec", (1, "no"))
    if dnssec[1].lower() not in ("yes", "true", "1", "allow-downgrade"):
        findings.append(Finding(
            "RES-003", "HIGH", dnssec[0],
            f"DNSSEC validation is disabled or invalid ({dnssec[1]}), allowing spoofed DNS responses.",
            "Set DNSSEC=yes (or allow-downgrade during transition)."
        ))

    dot = settings.get("dnsovertls", (1, "no"))
    if dot[1].lower() not in ("yes", "true", "1", "opportunistic"):
        findings.append(Finding(
            "RES-004", "MEDIUM", dot[0],
            f"DNSOverTLS is disabled or invalid ({dot[1]}), sending DNS queries in plaintext.",
            "Set DNSOverTLS=yes (or opportunistic) with DoT-capable upstream resolvers."
        ))

    if "fallbackdns" in settings and settings["fallbackdns"][1] != "":
        findings.append(Finding(
            "RES-005", "LOW", settings["fallbackdns"][0],
            f"Non-empty FallbackDNS ({settings['fallbackdns'][1]}) may leak internal DNS queries to external resolvers.",
            "Set FallbackDNS= (empty) on enterprise hosts to prevent query leakage."
        ))

    return findings


def run_self_test() -> int:
    bad = """
[Resolve]
LLMNR=yes
MulticastDNS=yes
DNSSEC=maybe
DNSOverTLS=no
FallbackDNS=8.8.8.8 1.1.1.1
"""
    good = """
[Resolve]
DNS=9.9.9.9#dns.quad9.net
FallbackDNS= # explicitly cleared
LLMNR=no # disable responder
MulticastDNS=no
DNSSEC=yes
DNSOverTLS=yes
"""
    fb = audit_resolved(bad)
    fg = audit_resolved(good)
    ids = {f.rule_id for f in fb}
    assert {"RES-001", "RES-002", "RES-003", "RES-004", "RES-005"}.issubset(ids), f"Missing: {ids}"
    assert len(fg) == 0, f"False positives on hardened resolved.conf: {fg}"
    print(f"[PASS] resolved_auditor self-test passed ({len(fb)} findings on bad, 0 on hardened + SNI & inline comments & allowlist).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="systemd-resolved Security Auditor")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.path:
        ap.error("Provide a resolved.conf path or --self-test")
    with open(args.path, "r", encoding="utf-8") as fh:
        findings = audit_resolved(fh.read())
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
