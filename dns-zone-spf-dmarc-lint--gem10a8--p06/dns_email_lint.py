#!/usr/bin/env python3
"""Offline DNS Zone SPF / DMARC / DKIM Email Authentication Auditor CLI (V3)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path


def _unfold_zone_lines(zone_text: str) -> list[tuple[int, str]]:
    """Unfold multi-line parenthesized DNS zone records while preserving starting line numbers."""
    records: list[tuple[int, str]] = []
    buf: list[str] = []
    start_line = 0
    depth = 0
    for idx, raw in enumerate(zone_text.splitlines(), 1):
        # Strip comments outside quotes
        cleaned = []
        in_q = False
        for ch in raw:
            if ch == '"':
                in_q = not in_q
            if ch == ';' and not in_q:
                break
            cleaned.append(ch)
        line = "".join(cleaned).strip()
        if not line:
            continue
        if depth == 0:
            start_line = idx
            buf = []
        for ch in line:
            if ch == '(':
                depth += 1
            elif ch == ')' and depth > 0:
                depth -= 1
        buf.append(line.replace("(", " ").replace(")", " "))
        if depth == 0:
            records.append((start_line, " ".join(buf)))
    if buf and depth > 0:
        records.append((start_line, " ".join(buf)))
    return records


def _extract_owner_and_txt(rec: str) -> tuple[str, str]:
    """Extract owner label (default '@') and concatenated TXT value from all quoted strings."""
    quoted = re.findall(r'"((?:[^"\\]|\\.)*)"', rec)
    owner_part = rec.split('"', 1)[0].strip() if quoted else rec
    tokens = owner_part.split()
    owner = "@"
    if tokens and tokens[0].upper() not in ("IN", "TXT") and not tokens[0].isdigit():
        owner = tokens[0].lower().rstrip(".")
    if quoted:
        val = "".join(quoted).replace('\\"', '"')
    else:
        m = re.search(r"\bTXT\b\s+(.+)$", rec, re.I)
        val = m.group(1).strip() if m else rec.strip()
    return owner, val


def audit_zone(zone_text: str) -> list[dict]:
    findings: list[dict] = []
    spf_by_owner: dict[str, int] = defaultdict(int)
    dmarc_by_owner: dict[str, int] = defaultdict(int)

    for lineno, rec in _unfold_zone_lines(zone_text):
        owner, val = _extract_owner_and_txt(rec)
        low = val.lower().strip()

        # SPF checks
        if low.startswith("v=spf1"):
            spf_by_owner[owner] += 1
            tokens = low.split()
            lookups = 0
            for t in tokens[1:]:
                if t.startswith(("include:", "a", "mx", "ptr", "exists:", "redirect=")):
                    base = t.lstrip("+-~?")
                    if base == "a" or base.startswith(("a:", "a/")) or base == "mx" or base.startswith(("mx:", "mx/")) or base.startswith(("include:", "ptr", "exists:", "redirect=")):
                        lookups += 1
                if t.lstrip("+-~?").startswith("ptr"):
                    findings.append({"rule": "DNS003", "severity": "MEDIUM", "line": lineno, "msg": f"({owner}) Deprecated SPF 'ptr' mechanism (RFC 7208 §5.5)."})
            if lookups > 10:
                findings.append({"rule": "DNS001", "severity": "HIGH", "line": lineno, "msg": f"({owner}) SPF requires {lookups} DNS lookups (RFC 7208 limit is 10; PermError risk)."})
            if "+all" in tokens:
                findings.append({"rule": "DNS002", "severity": "CRITICAL", "line": lineno, "msg": f"({owner}) SPF uses '+all' (allows any server worldwide to spoof)."})
            elif "?all" in tokens:
                findings.append({"rule": "DNS004", "severity": "MEDIUM", "line": lineno, "msg": f"({owner}) SPF uses '?all' (neutral policy offers no spoofing protection)."})

        # DMARC checks
        elif low.startswith("v=dmarc1"):
            dmarc_by_owner[owner] += 1
            tags = {k.lower(): v for k, v in re.findall(r"([a-zA-Z]+)\s*=\s*([^;\s]+)", val)}
            p = tags.get("p", "").lower()
            if p == "none":
                findings.append({"rule": "DNS005", "severity": "HIGH", "line": lineno, "msg": f"({owner}) DMARC policy p=none (monitoring only; no enforcement)."})
            elif p not in ("quarantine", "reject"):
                findings.append({"rule": "DNS005", "severity": "HIGH", "line": lineno, "msg": f"({owner}) DMARC missing or invalid policy p='{p}'."})
            if "pct" in tags:
                try:
                    pct = int(tags["pct"])
                    if pct < 0 or pct > 100:
                        findings.append({"rule": "DNS006", "severity": "HIGH", "line": lineno, "msg": f"({owner}) Invalid DMARC pct={tags['pct']} (must be 0..100)."})
                    elif pct < 100:
                        findings.append({"rule": "DNS006", "severity": "MEDIUM", "line": lineno, "msg": f"({owner}) DMARC pct={pct} (< 100% enforcement)."})
                except ValueError:
                    findings.append({"rule": "DNS006", "severity": "HIGH", "line": lineno, "msg": f"({owner}) Non-numeric DMARC pct='{tags['pct']}'."})
            if "rua" not in tags:
                findings.append({"rule": "DNS010", "severity": "LOW", "line": lineno, "msg": f"({owner}) DMARC missing rua= aggregate reporting URI."})

        # DKIM checks
        elif low.startswith("v=dkim1"):
            tags = {k.lower(): v for k, v in re.findall(r"([a-zA-Z]+)\s*=\s*([^;\s]+)", val)}
            if "y" in tags.get("t", "").lower().split(":"):
                findings.append({"rule": "DNS007", "severity": "MEDIUM", "line": lineno, "msg": f"({owner}) DKIM testing mode t=y enabled."})
            key_type = tags.get("k", "rsa").lower()
            pub = tags.get("p", "")
            # Empty p= is a valid revoked key per RFC 6376; Ed25519 keys are ~44 base64 chars
            if pub and key_type == "rsa" and len(pub) < 180:
                findings.append({"rule": "DNS008", "severity": "HIGH", "line": lineno, "msg": f"({owner}) RSA DKIM public key too short ({len(pub)} b64 chars; likely < 1024-bit)."})

    for owner, cnt in spf_by_owner.items():
        if cnt > 1:
            findings.append({"rule": "DNS009", "severity": "CRITICAL", "line": 0, "msg": f"({owner}) Multiple SPF records ({cnt}) for same hostname cause RFC 7208 PermError."})
    for owner, cnt in dmarc_by_owner.items():
        if cnt > 1:
            findings.append({"rule": "DNS011", "severity": "CRITICAL", "line": 0, "msg": f"({owner}) Multiple DMARC records ({cnt}) invalidate RFC 7489 evaluation."})
    if not dmarc_by_owner:
        findings.append({"rule": "DNS005", "severity": "HIGH", "line": 0, "msg": "No DMARC record found in zone."})
    return findings


def self_test() -> int:
    bad_zone = '''
@ IN TXT "v=spf1 include:a.com include:b.com include:c.com include:d.com include:e.com include:f.com" " include:g.com include:h.com include:i.com include:j.com include:k.com +all"
@ IN TXT "v=spf1 mx -all"
_dmarc IN TXT "v=DMARC1; p=none; pct=50"
s1._domainkey IN TXT "v=DKIM1; T=Y; P=AAAAB3NzaC1yc2E"
'''
    good_zone = '''
@ IN TXT "v=spf1 include:_spf.google.com -all"
mail IN TXT "v=spf1 ip4:198.51.100.10 -all"
_dmarc IN TXT "v=DMARC1; p=reject; pct=100; rua=mailto:dmarc@example.com"
s1._domainkey IN TXT (
    "v=DKIM1; k=rsa; p=MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEA"
    "1234567890abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "1234567890abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "1234567890abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
)
ed._domainkey IN TXT "v=DKIM1; k=ed25519; p=11qYAYKxCrfVS/7TyWQHOg7hcvPapiMlrwIaaPcHURo="
'''
    r_bad = {f["rule"] for f in audit_zone(bad_zone)}
    r_good = audit_zone(good_zone)
    assert {"DNS001", "DNS002", "DNS005", "DNS006", "DNS007", "DNS008", "DNS009"}.issubset(r_bad), f"Missing rules: {r_bad}"
    assert len(r_good) == 0, f"Unexpected findings on valid multi-string/Ed25519/multi-owner zone: {r_good}"
    print("dns_email_lint self-test: 2/2 PASS (including multi-string TXT, per-owner SPF, Ed25519 DKIM)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline DNS SPF/DMARC/DKIM Auditor")
    ap.add_argument("zone_file", nargs="?", help="Path to DNS zone/TXT file")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.zone_file:
        ap.print_help()
        return 2
    try:
        text = Path(args.zone_file).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    findings = audit_zone(text)
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} (L{f['line']}): {f['msg']}")
        if not findings:
            print("OK: 0 findings.")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
