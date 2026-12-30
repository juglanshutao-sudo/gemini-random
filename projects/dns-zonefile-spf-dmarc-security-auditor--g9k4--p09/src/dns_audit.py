#!/usr/bin/env python3
"""Offline DNS BIND zonefile, SPF, DKIM & DMARC security auditor (V2)."""
from __future__ import annotations
import argparse, json, pathlib, re, sys
from dataclasses import dataclass, asdict

TAKEOVER_SUFFIXES = (
    ".github.io.", ".herokuapp.com.", ".s3.amazonaws.com.", ".azurewebsites.net.",
    ".pantheonsite.io.", ".netlify.app.", ".vercel.app.", ".cloudfront.net.", ".gitlab.io.",
)


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str


def _strip_bind_comment(raw: str) -> str:
    in_q = False
    buf = []
    i = 0
    while i < len(raw):
        ch = raw[i]
        if ch == "\\" and in_q and i + 1 < len(raw):
            buf.append(ch); buf.append(raw[i + 1]); i += 2; continue
        if ch == '"':
            in_q = not in_q
        if ch == ";" and not in_q:
            break
        buf.append(ch)
        i += 1
    return "".join(buf)


def unfold_zone_records(text: str) -> list[tuple[int, str, str]]:
    """Unfold RFC 1035 parenthesized multiline records and track owner names."""
    records: list[tuple[int, str, str]] = []
    buf: list[str] = []
    start_line = 0
    paren_depth = 0
    last_owner = "@"

    for idx, raw in enumerate(text.splitlines(), start=1):
        cleaned = _strip_bind_comment(raw)
        if not cleaned.strip():
            continue
        if paren_depth == 0 and cleaned.lstrip().startswith("$"):
            continue
        if paren_depth == 0:
            start_line = idx
            buf = [cleaned]
        else:
            buf.append(cleaned)
        # Count unquoted parens
        in_q = False
        for i, ch in enumerate(cleaned):
            if ch == '"' and (i == 0 or cleaned[i - 1] != "\\"):
                in_q = not in_q
            elif not in_q:
                if ch == "(": paren_depth += 1
                elif ch == ")": paren_depth = max(0, paren_depth - 1)
        if paren_depth == 0:
            joined = " ".join(buf)
            # Remove outer unquoted parens
            joined_clean = re.sub(r'(?<!")([()])(?!")', " ", joined)
            if cleaned and not buf[0][0].isspace():
                owner = joined_clean.strip().split()[0].lower()
                last_owner = owner
            else:
                owner = last_owner
            records.append((start_line, owner, joined_clean.strip()))
            buf = []
    return records


def audit_zonefile(text: str) -> list[Finding]:
    findings: list[Finding] = []
    spf_by_owner: dict[str, list[tuple[int, str]]] = {}
    dmarc_by_owner: dict[str, list[tuple[int, str]]] = {}

    for ln, owner, rec in unfold_zone_records(text):
        # Identify RRtype token (A, AAAA, CNAME, TXT, MX, etc.)
        m_rr = re.search(r"\b(A|AAAA|CNAME|TXT|MX|NS|CAA|SRV)\b", rec, re.IGNORECASE)
        if not m_rr:
            continue
        rrtype = m_rr.group(1).upper()

        if owner == "*" and rrtype in {"A", "AAAA", "CNAME"}:
            findings.append(Finding("DNS001", "MEDIUM", ln, "Wildcard A/AAAA/CNAME record increases subdomain takeover blast radius"))

        if rrtype == "CNAME":
            m_c = re.search(r"\bCNAME\s+(\S+)", rec, re.IGNORECASE)
            if m_c:
                tgt = m_c.group(1).lower()
                if not tgt.endswith("."): tgt += "."
                if any(tgt.endswith(s) for s in TAKEOVER_SUFFIXES):
                    findings.append(Finding("DNS002", "HIGH", ln, f"CNAME points to third-party host '{m_c.group(1)}' (subdomain takeover risk)"))

        if rrtype == "TXT":
            quoted = re.findall(r'"((?:[^"\\]|\\.)*)"', rec)
            txt_val = "".join(quoted) if quoted else rec.split("TXT", 1)[-1].strip()
            low = txt_val.lower().strip()
            if low.startswith("v=spf1"):
                spf_by_owner.setdefault(owner, []).append((ln, txt_val))
            if low.startswith("v=dmarc1"):
                dmarc_by_owner.setdefault(owner, []).append((ln, txt_val))
            if ("_domainkey" in owner or low.startswith("v=dkim1")) and not re.search(r"\bk\s*=\s*ed25519\b", low):
                m_p = re.search(r"(?<![A-Za-z0-9_])p=([A-Za-z0-9+/=]+)", txt_val)
                if m_p and 0 < len(m_p.group(1)) < 350:
                    findings.append(Finding("DNS009", "HIGH", ln, "DKIM RSA public key appears < 2048 bits (use >= 2048-bit RSA or ed25519)"))

    # Root SPF check (only '@' or apex)
    if "@" not in spf_by_owner:
        findings.append(Finding("DNS003", "HIGH", 1, "Zone lacks a root '@' SPF (v=spf1) TXT record"))

    for owner, entries in spf_by_owner.items():
        if len(entries) > 1:
            findings.append(Finding("DNS004", "HIGH", entries[1][0], f"Multiple SPF records ({len(entries)}) for owner '{owner}' cause RFC 7208 PermError"))
        for ln, spf in entries:
            tokens = spf.split()
            dns_lookups = sum(1 for tok in tokens[1:] if re.match(r"^[+\-~?]?(include:|a($|[:/])|mx($|[:/])|ptr($|[:/])|exists:|redirect=)", tok, re.IGNORECASE))
            if dns_lookups > 10:
                findings.append(Finding("DNS005", "HIGH", ln, f"SPF for '{owner}' requires {dns_lookups} DNS lookups (>10 PermError)"))
            if any(re.match(r"^(\+?all|\+?ip4:0\.0\.0\.0/0|\+?ip6:::/0)$", tok, re.IGNORECASE) for tok in tokens):
                findings.append(Finding("DNS006", "CRITICAL", ln, f"SPF for '{owner}' authorizes entire Internet (+all / 0.0.0.0/0)"))
            elif any(re.match(r"^\?all$", tok, re.IGNORECASE) for tok in tokens):
                findings.append(Finding("DNS006", "HIGH", ln, f"SPF for '{owner}' uses neutral '?all'"))
            if any(re.match(r"^[+\-~?]?ptr($|[:/])", tok, re.IGNORECASE) for tok in tokens):
                findings.append(Finding("DNS010", "MEDIUM", ln, "Deprecated 'ptr' mechanism in SPF (RFC 7208 §5.5)"))

    dmarc_root = [v for k, v in dmarc_by_owner.items() if k.startswith("_dmarc")]
    if not dmarc_root:
        findings.append(Finding("DNS007", "HIGH", 1, "Zone lacks a _dmarc (v=DMARC1) TXT record"))
    else:
        for entries in dmarc_root:
            if len(entries) > 1:
                findings.append(Finding("DNS012", "HIGH", entries[1][0], "Duplicate _dmarc TXT records cause RFC 7489 failure"))
            for ln, dmarc in entries:
                if re.search(r"\bp\s*=\s*none\b", dmarc, re.IGNORECASE) or re.search(r"\bpct\s*=\s*0\b", dmarc, re.IGNORECASE):
                    findings.append(Finding("DNS008", "MEDIUM", ln, "DMARC policy is ineffective ('p=none' or 'pct=0')"))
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
