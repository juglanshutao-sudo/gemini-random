#!/usr/bin/env python3
"""Offline Caddyfile v2 reverse-proxy, TLS & header security auditor (V2)."""
from __future__ import annotations
import argparse, json, pathlib, re, sys
from dataclasses import dataclass, asdict


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str


def strip_caddy_comment(raw: str) -> str:
    """Strip '#' comments only at line start or after unquoted whitespace."""
    in_q = False
    out = []
    for i, ch in enumerate(raw):
        if ch == '"' and (i == 0 or raw[i - 1] != "\\"):
            in_q = not in_q
        if ch == "#" and not in_q and (i == 0 or raw[i - 1].isspace()):
            break
        out.append(ch)
    return "".join(out).strip()


def audit_caddyfile(text: str) -> list[Finding]:
    findings: list[Finding] = []
    lines = text.splitlines()
    brace_depth = 0

    # Per-site tracking
    in_site = False
    site_header_line = 0
    site_has_hsts = False
    site_has_rp = False

    # Sub-block tracking
    in_rp_block = False
    rp_depth = 0
    rp_has_https_upstream = False
    rp_has_host_override = False
    rp_start_line = 0

    in_fs_block = False
    fs_depth = 0

    def flush_site():
        nonlocal in_site, site_has_hsts, site_has_rp
        if in_site and site_has_rp and not site_has_hsts:
            findings.append(Finding("CAD010", "MEDIUM", site_header_line or 1, "Reverse proxy site lacks positive Strict-Transport-Security (HSTS) header"))
        in_site = False
        site_has_hsts = False
        site_has_rp = False

    for idx, raw in enumerate(lines, start=1):
        line = strip_caddy_comment(raw)
        if not line:
            continue

        # Site block opening at depth 0 (single-line or multiline)
        if brace_depth == 0 and "{" in line:
            site_addr = line.split("{", 1)[0].strip()
            if site_addr and not site_addr.startswith("("):
                in_site = True
                site_header_line = idx
                site_has_hsts = False
                site_has_rp = False
                if re.search(r"(^|\s)(http://|:80\b)", site_addr) and not re.search(r"\b(localhost|127\.0\.0\.1|\[::1\])\b", site_addr):
                    findings.append(Finding("CAD001", "HIGH", idx, f"Plaintext HTTP site address disables Automatic HTTPS: '{site_addr}'"))

        # Exposed Admin API
        if re.search(r"^\s*admin\s+(0\.0\.0\.0|::)?:\d+", line):
            findings.append(Finding("CAD011", "CRITICAL", idx, "Caddy Admin API bound to non-loopback address (unauthenticated config/RCE risk)"))

        if re.search(r"\bauto_https\s+(off|disable_redirects)\b", line):
            findings.append(Finding("CAD002", "HIGH", idx, "Global 'auto_https off/disable_redirects' weakens automatic TLS enforcement"))
        if re.search(r"\btls\s+internal\b", line):
            findings.append(Finding("CAD003", "MEDIUM", idx, "'tls internal' uses local self-signed CA; avoid on public-facing sites"))
        if re.search(r"\btls_insecure_skip_verify\b", line):
            findings.append(Finding("CAD004", "CRITICAL", idx, "'tls_insecure_skip_verify' disables upstream TLS certificate verification (MITM risk)"))

        # file_server browse (single-line or multiline block)
        if re.search(r"\bfile_server\b", line):
            if re.search(r"\bbrowse\b", line):
                findings.append(Finding("CAD005", "HIGH", idx, "'file_server browse' exposes directory listings"))
            elif line.endswith("{"):
                in_fs_block = True
                fs_depth = brace_depth + 1
        elif in_fs_block and re.search(r"\bbrowse\b", line):
            findings.append(Finding("CAD005", "HIGH", idx, "Multiline 'file_server { browse }' exposes directory listings"))

        # Per-site positive HSTS check (ignore header_up, -Strict-Transport-Security, max-age=0)
        if re.search(r"\b(header|header_down)\b", line) and not re.search(r"\bheader_up\b", line):
            if re.search(r"\bStrict-Transport-Security\b", line, re.IGNORECASE) and not re.search(r"-Strict-Transport-Security", line, re.IGNORECASE):
                m_age = re.search(r"max-age=(\d+)", line, re.IGNORECASE)
                if m_age and int(m_age.group(1)) > 0:
                    site_has_hsts = True

        if re.search(r"\btrusted_proxies\b.*\b(0\.0\.0\.0/0|::/0)\b", line):
            findings.append(Finding("CAD006", "CRITICAL", idx, "'trusted_proxies 0.0.0.0/0' trusts arbitrary X-Forwarded-For spoofing"))
        if re.search(r"\bX-Real-IP\s+\{http\.request\.remote\.host\}", line):
            findings.append(Finding("CAD007", "LOW", idx, "Setting X-Real-IP from {http.request.remote.host} can be empty under TLS 1.3 Early-Data"))

        # reverse_proxy (including inside single-line handle blocks)
        if re.search(r"\breverse_proxy\b", line):
            site_has_rp = True
            rp_start_line = idx
            rp_has_https_upstream = bool(re.search(r"\bhttps://", line))
            rp_has_host_override = False
            if re.search(r"\breverse_proxy\b.*(\bhttps?://\{|\{http\.request\.)", line):
                findings.append(Finding("CAD008", "CRITICAL", idx, "Dynamic placeholder in reverse_proxy upstream URL creates SSRF risk"))
            if line.endswith("{"):
                in_rp_block = True
                rp_depth = brace_depth + 1
            elif rp_has_https_upstream:
                findings.append(Finding("CAD009", "MEDIUM", idx, "HTTPS reverse_proxy without explicit 'header_up Host {upstream_hostport}' can break SNI/Host routing"))

        if in_rp_block:
            if re.search(r"^\s*to\s+.*\{http\.request\.", line):
                findings.append(Finding("CAD008", "CRITICAL", idx, "Dynamic placeholder in reverse_proxy 'to' directive creates SSRF risk"))
            if re.search(r"\bheader_up\s+Host\s+(\{upstream_hostport\}|\{upstream_host\}|[A-Za-z0-9.-]+)", line):
                if "{http.request.host}" not in line:
                    rp_has_host_override = True

        brace_depth += line.count("{") - line.count("}")
        if in_rp_block and brace_depth < rp_depth:
            if rp_has_https_upstream and not rp_has_host_override:
                findings.append(Finding("CAD009", "MEDIUM", rp_start_line, "HTTPS reverse_proxy block lacks explicit 'header_up Host {upstream_hostport}'"))
            in_rp_block = False
        if in_fs_block and brace_depth < fs_depth:
            in_fs_block = False
        if brace_depth <= 0:
            brace_depth = 0
            flush_site()

    flush_site()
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
