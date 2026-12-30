#!/usr/bin/env python3
"""Offline DNS BIND zonefile, SPF, DKIM & DMARC security auditor (RFC 7208 / RFC 7489)."""
from __future__ import annotations
import argparse, json, pathlib, re, sys
from dataclasses import dataclass, asdict

TAKEOVER_SUFFIXES = (".github.io.", ".herokuapp.com.", ".s3.amazonaws.com.", ".azurewebsites.net.", ".pantheonsite.io.")


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str


def audit_zonefile(text: str) -> list[Finding]:
    findings: list[Finding] = []
    spf_lines: list[tuple[int, str]] = []
    dmarc_lines: list[tuple[int, str]] = []

    for idx, raw in enumerate(text.splitlines(), start=1):
        in_q = False
        buf = []
        for ch in raw:
            if ch == '"':
                in_q = not in_q
            if ch == ';' and not in_q:
                break
            buf.append(ch)
        line = "".join(buf).strip()
        if not line or line.startswith("$"):
            continue

        # Wildcard A/CNAME hazard
        if re.match(r"^\*\s+.*\b(A|AAAA|CNAME)\b", line, re.IGNORECASE):
            findings.append(Finding("DNS001", "MEDIUM", idx, "Wildcard A/AAAA/CNAME record increases subdomain spoofing/takeover blast radius"))

        # Dangling CNAME takeover candidate
        m_cname = re.search(r"\bCNAME\s+(\S+)", line, re.IGNORECASE)
        if m_cname:
            target = m_cname.group(1).lower()
            if not target.endswith("."):
                target += "."
            if any(target.endswith(suf) for suf in TAKEOVER_SUFFIXES):
                findings.append(Finding("DNS002", "HIGH", idx, f"CNAME points to third-party cloud host '{m_cname.group(1)}' (verify ownership to prevent subdomain takeover)"))

        # TXT record extraction (join adjacent quoted strings)
        if re.search(r"\bTXT\b", line, re.IGNORECASE):
            quoted = re.findall(r'"([^"]*)"', line)
            txt_val = "".join(quoted) if quoted else line.split("TXT", 1)[-1].strip()
            low = txt_val.lower()
            if low.startswith("v=spf1"):
                spf_lines.append((idx, txt_val))
            if low.startswith("v=dmarc1"):
                dmarc_lines.append((idx, txt_val))
            if "p=" in low and "k=rsa" in low and len(re.findall(r"p=([A-Za-z0-9+/=]+)", txt_val)) > 0:
                pub = re.findall(r"p=([A-Za-z0-9+/=]+)", txt_val)[0]
                if 0 < len(pub) < 200:
                    findings.append(Finding("DNS009", "HIGH", idx, "DKIM RSA public key appears shorter than 1024 bits (use >= 2048-bit RSA)"))

    # SPF checks
    if len(spf_lines) == 0:
        findings.append(Finding("DNS003", "HIGH", 1, "Zone lacks a root SPF (v=spf1) TXT record"))
    elif len(spf_lines) > 1:
        findings.append(Finding("DNS004", "HIGH", spf_lines[1][0], f"Multiple SPF records ({len(spf_lines)}) cause RFC 7208 PermError"))

    for ln, spf in spf_lines:
        tokens = spf.split()
        # Count RFC 7208 §4.6.4 DNS-querying mechanisms
        dns_lookups = sum(
            1 for tok in tokens[1:]
            if re.match(r"^[+\-~?]?(include:|a($|[:/])|mx($|[:/])|ptr($|[:/])|exists:|redirect=)", tok, re.IGNORECASE)
        )
        if dns_lookups > 10:
            findings.append(Finding("DNS005", "HIGH", ln, f"SPF record requires {dns_lookups} DNS lookups (exceeds RFC 7208 limit of 10 -> PermError)"))
        if any(re.match(r"^\+?all$", tok, re.IGNORECASE) for tok in tokens):
            findings.append(Finding("DNS006", "CRITICAL", ln, "SPF uses '+all' / 'all', authorizing any IP on the Internet to spoof mail"))
        elif any(re.match(r"^\?all$", tok, re.IGNORECASE) for tok in tokens):
            findings.append(Finding("DNS006", "HIGH", ln, "SPF uses neutral '?all' instead of '-all' or '~all'"))
        if any(re.match(r"^[+\-~?]?ptr($|[:/])", tok, re.IGNORECASE) for tok in tokens):
            findings.append(Finding("DNS010", "MEDIUM", ln, "Deprecated 'ptr' mechanism in SPF (RFC 7208 §5.5)"))

    # DMARC checks
    if len(dmarc_lines) == 0:
        findings.append(Finding("DNS007", "HIGH", 1, "Zone lacks a _dmarc (v=DMARC1) TXT record"))
    else:
        for ln, dmarc in dmarc_lines:
            if re.search(r"\bp\s*=\s*none\b", dmarc, re.IGNORECASE):
                findings.append(Finding("DNS008", "MEDIUM", ln, "DMARC policy is 'p=none' (monitoring only; does not reject spoofed mail)"))
            if not re.search(r"\brua\s*=", dmarc, re.IGNORECASE):
                findings.append(Finding("DNS011", "LOW", ln, "DMARC record lacks 'rua=' aggregate reporting URI"))

    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit DNS BIND zonefile & SPF/DKIM/DMARC security")
    ap.add_argument("path", type=pathlib.Path)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    findings = audit_zonefile(args.path.read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
