"""HTTP Content-Security-Policy (CSP) and security headers static auditor (V2)."""
from __future__ import annotations
import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional


@dataclass
class Finding:
    rule_id: str
    severity: str  # HIGH | MEDIUM | LOW
    directive: str
    message: str


BYPASS_HOSTS = {
    "www.googletagmanager.com",
    "googletagmanager.com",
    "ajax.googleapis.com",
    "cdnjs.cloudflare.com",
    "cdn.jsdelivr.net",
}
KEYWORDS = {"self", "none", "unsafe-inline", "unsafe-eval", "strict-dynamic", "wasm-unsafe-eval"}


def _norm_token(tok: str) -> str:
    low = tok.lower()
    if low.startswith("'nonce-") or low.startswith("'sha256-") or low.startswith("'sha384-") or low.startswith("'sha512-"):
        return tok
    return low


def parse_csp(header_val: str) -> Dict[str, List[str]]:
    directives: Dict[str, List[str]] = {}
    for part in header_val.split(";"):
        tokens = part.strip().split()
        if not tokens:
            continue
        name = tokens[0].lower()
        if name not in directives:
            directives[name] = [_norm_token(t) for t in tokens[1:]]
    return directives


def _audit_script_list(dname: str, srcs: List[str], findings: List[Finding]) -> None:
    has_strict = "'strict-dynamic'" in srcs
    if "'unsafe-inline'" in srcs and not has_strict:
        findings.append(Finding("CSP004", "HIGH", dname, "'unsafe-inline' allows arbitrary inline script execution (XSS)."))
    if "'unsafe-eval'" in srcs:
        findings.append(Finding("CSP005", "HIGH", dname, "'unsafe-eval' allows dynamic code evaluation via eval()."))
    if any(s in ("*", "http:", "data:", "blob:", "filesystem:") for s in srcs):
        findings.append(Finding("CSP006", "HIGH", dname, "Wildcard, http:, data:, blob:, or filesystem: scheme allows script injection."))
    for s in srcs:
        host = s.replace("https://", "").replace("http://", "").split("/")[0].split(":")[0].lower()
        if host in BYPASS_HOSTS and not has_strict:
            findings.append(Finding("CSP007", "MEDIUM", dname, f"Allowlisted host '{host}' hosts JSONP/AngularJS CSP bypass endpoints."))


def audit_headers(headers: Dict[str, str]) -> List[Finding]:
    norm = {k.lower().strip(): v.strip() for k, v in headers.items()}
    findings: List[Finding] = []

    csp_raw = norm.get("content-security-policy", "")
    if not csp_raw:
        findings.append(Finding("CSP001", "HIGH", "content-security-policy", "Missing or empty Content-Security-Policy header."))
    else:
        policies = [parse_csp(p) for p in csp_raw.split(",") if p.strip()]
        for pol in policies:
            for dname, srcs in pol.items():
                for tok in srcs:
                    if tok.lower() in KEYWORDS:
                        findings.append(Finding("CSP002", "HIGH", dname, f"Unquoted CSP keyword '{tok}' treated as hostname instead of '{tok}'."))

            # Empty directive (`script-src ;`) explicitly means 'none' and must NOT fall back to default-src
            if "script-src" in pol:
                _audit_script_list("script-src", pol["script-src"], findings)
            elif "default-src" in pol:
                _audit_script_list("script-src", pol["default-src"], findings)
            else:
                findings.append(Finding("CSP003", "HIGH", "script-src", "Neither 'script-src' nor 'default-src' is defined."))

            # CSP Level 3 script-src-elem & script-src-attr override script-src
            for sub in ("script-src-elem", "script-src-attr"):
                if sub in pol:
                    _audit_script_list(sub, pol[sub], findings)

            eff_obj = pol["object-src"] if "object-src" in pol else pol.get("default-src")
            if eff_obj not in (["'none'"], []):
                findings.append(Finding("CSP008", "MEDIUM", "object-src", "Set object-src 'none' to block legacy plugin execution."))

            if "base-uri" not in pol:
                findings.append(Finding("CSP009", "MEDIUM", "base-uri", "Missing 'base-uri' directive (does not fall back to default-src)."))

            if "frame-ancestors" not in pol and "x-frame-options" not in norm:
                findings.append(Finding("CSP010", "MEDIUM", "frame-ancestors", "Missing both CSP 'frame-ancestors' and 'X-Frame-Options' clickjacking protection."))

    hsts = norm.get("strict-transport-security", "")
    m_age = re.search(r"\bmax-age\s*=\s*(\d+)", hsts, re.I)
    if not m_age or int(m_age.group(1)) < 15768000:
        findings.append(Finding("HDR001", "MEDIUM", "strict-transport-security", "Missing or weak Strict-Transport-Security max-age (< 15768000s / 6 months)."))
    if norm.get("x-content-type-options", "").lower() != "nosniff":
        findings.append(Finding("HDR002", "LOW", "x-content-type-options", "Set 'X-Content-Type-Options: nosniff'."))
    if "referrer-policy" not in norm:
        findings.append(Finding("HDR003", "LOW", "referrer-policy", "Missing Referrer-Policy header."))

    return findings


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="HTTP CSP & security headers auditor")
    ap.add_argument("headers_json")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    with open(args.headers_json, encoding="utf-8") as f:
        headers = json.load(f)
    findings = audit_headers(headers)
    if args.json:
        print(json.dumps([asdict(x) for x in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} {f.directive}: {f.message}")
    return 1 if any(f.severity == "HIGH" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
