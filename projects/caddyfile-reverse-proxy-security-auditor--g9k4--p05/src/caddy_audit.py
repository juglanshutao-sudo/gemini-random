#!/usr/bin/env python3
"""Offline Caddyfile v2 reverse-proxy, TLS & header security auditor."""
from __future__ import annotations
import argparse, json, pathlib, re, sys
from dataclasses import dataclass, asdict


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str


def audit_caddyfile(text: str) -> list[Finding]:
    findings: list[Finding] = []
    lines = text.splitlines()
    has_hsts = False
    has_reverse_proxy = False
    in_site = False
    site_header_line = 0
    brace_depth = 0
    in_rp_block = False
    rp_depth = 0
    rp_has_https_upstream = False
    rp_has_host_override = False
    rp_start_line = 0

    for idx, raw in enumerate(lines, start=1):
        line = re.sub(r"(?<!\\)#.*$", "", raw).strip()
        if not line:
            continue

        # Site block opening at depth 0
        if brace_depth == 0 and line.endswith("{"):
            site_addr = line[:-1].strip()
            if site_addr and not site_addr.startswith("("):
                in_site = True
                site_header_line = idx
                if re.search(r"(^|\s)(http://|:80\b)", site_addr):
                    findings.append(Finding("CAD001", "HIGH", idx, f"Plaintext HTTP site address disables Automatic HTTPS: '{site_addr}'"))

        # Directives inside site
        if re.search(r"\bauto_https\s+off\b", line):
            findings.append(Finding("CAD002", "HIGH", idx, "Global 'auto_https off' disables automatic TLS & HTTP->HTTPS redirects"))
        if re.search(r"\btls\s+internal\b", line):
            findings.append(Finding("CAD003", "MEDIUM", idx, "'tls internal' uses local self-signed CA; avoid on public-facing sites"))
        if re.search(r"\btls_insecure_skip_verify\b", line):
            findings.append(Finding("CAD004", "CRITICAL", idx, "'tls_insecure_skip_verify' disables upstream TLS certificate verification (MITM risk)"))
        if re.search(r"\bfile_server\b.*\bbrowse\b", line):
            findings.append(Finding("CAD005", "HIGH", idx, "'file_server browse' exposes directory listings"))
        if re.search(r"\bStrict-Transport-Security\b", line, re.IGNORECASE) and not re.search(r"^\s*header\s+-Strict-Transport-Security", line, re.IGNORECASE):
            has_hsts = True
        if re.search(r"\bheader_up\s+Host\s+\{http\.request\.host\}", line):
            pass
        if re.search(r"\btrusted_proxies\b.*\b(0\.0\.0\.0/0|::/0)\b", line):
            findings.append(Finding("CAD006", "CRITICAL", idx, "'trusted_proxies 0.0.0.0/0' trusts arbitrary X-Forwarded-For spoofing"))
        if re.search(r"\bX-Real-IP\s+\{http\.request\.remote\.host\}", line):
            findings.append(Finding("CAD007", "LOW", idx, "Setting X-Real-IP from {http.request.remote.host} can be empty under TLS 1.3 Early-Data"))

        if re.search(r"^\s*reverse_proxy\b", line):
            has_reverse_proxy = True
            rp_start_line = idx
            rp_has_https_upstream = bool(re.search(r"\bhttps://", line))
            rp_has_host_override = False
            if re.search(r"\bhttps?://\{", line):
                findings.append(Finding("CAD008", "CRITICAL", idx, "Dynamic placeholder in reverse_proxy upstream URL creates SSRF risk"))
            if line.endswith("{"):
                in_rp_block = True
                rp_depth = brace_depth + 1
            elif rp_has_https_upstream:
                findings.append(Finding("CAD009", "MEDIUM", idx, "HTTPS reverse_proxy without explicit 'header_up Host {upstream_hostport}' can break SNI/Host routing"))

        if in_rp_block and re.search(r"\bheader_up\s+Host\b", line):
            rp_has_host_override = True

        brace_depth += line.count("{") - line.count("}")
        if in_rp_block and brace_depth < rp_depth:
            if rp_has_https_upstream and not rp_has_host_override:
                findings.append(Finding("CAD009", "MEDIUM", rp_start_line, "HTTPS reverse_proxy block lacks explicit 'header_up Host {upstream_hostport}'"))
            in_rp_block = False
        if brace_depth <= 0:
            brace_depth = 0
            in_site = False

    if has_reverse_proxy and not has_hsts:
        findings.append(Finding("CAD010", "MEDIUM", site_header_line or 1, "Reverse proxy site does not set Strict-Transport-Security (HSTS) header"))
    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit Caddyfile security")
    ap.add_argument("path", type=pathlib.Path)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    findings = audit_caddyfile(args.path.read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
