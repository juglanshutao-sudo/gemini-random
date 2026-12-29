"""HTTP Content-Security-Policy (CSP) and security headers static auditor CLI."""
from __future__ import annotations
import argparse
import json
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


def parse_csp(header_val: str) -> Dict[str, List[str]]:
    directives: Dict[str, List[str]] = {}
    for part in header_val.split(";"):
        tokens = part.strip().split()
        if not tokens:
            continue
        name = tokens[0].lower()
        if name not in directives:  # CSP spec: first occurrence wins
            directives[name] = tokens[1:]
    return directives


def audit_headers(headers: Dict[str, str]) -> List[Finding]:
    norm = {k.lower().strip(): v.strip() for k, v in headers.items()}
    findings: List[Finding] = []

    csp_raw = norm.get("content-security-policy", "")
    if not csp_raw:
        findings.append(Finding("CSP001", "HIGH", "content-security-policy", "Missing or empty Content-Security-Policy header."))
    else:
        # Support comma-separated multiple policies (addresses mdn-http-observatory#682)
        policies = [parse_csp(p) for p in csp_raw.split(",") if p.strip()]
        for pol in policies:
            # Flag unquoted keywords (addresses helmet#454)
            for dname, srcs in pol.items():
                for tok in srcs:
                    if tok.lower() in KEYWORDS:
                        findings.append(Finding("CSP002", "HIGH", dname, f"Unquoted CSP keyword '{tok}' treated as hostname instead of '{tok}'."))

            eff_script = pol.get("script-src") or pol.get("default-src")
            if eff_script is None:
                findings.append(Finding("CSP003", "HIGH", "script-src", "Neither 'script-src' nor 'default-src' is defined."))
            else:
                has_strict = "'strict-dynamic'" in eff_script
                if "'unsafe-inline'" in eff_script and not has_strict:
                    findings.append(Finding("CSP004", "HIGH", "script-src", "'unsafe-inline' allows arbitrary inline script execution (XSS)."))
                if "'unsafe-eval'" in eff_script:
                    findings.append(Finding("CSP005", "HIGH", "script-src", "'unsafe-eval' allows dynamic code evaluation via eval()."))
                if "*" in eff_script or "http:" in eff_script or "data:" in eff_script:
                    findings.append(Finding("CSP006", "HIGH", "script-src", "Wildcard, http:, or data: scheme in script-src allows script injection."))
                for s in eff_script:
                    host = s.replace("https://", "").replace("http://", "").split("/")[0].lower()
                    if host in BYPASS_HOSTS and not has_strict:
                        findings.append(Finding("CSP007", "MEDIUM", "script-src", f"Allowlisted host '{host}' hosts JSONP/AngularJS CSP bypass endpoints (csp-evaluator#61)."))

            eff_obj = pol.get("object-src") or pol.get("default-src")
            if eff_obj != ["'none'"]:
                findings.append(Finding("CSP008", "MEDIUM", "object-src", "Set object-src 'none' to block legacy plugin execution."))

            if "base-uri" not in pol:
                findings.append(Finding("CSP009", "MEDIUM", "base-uri", "Missing 'base-uri' directive (does not fall back to default-src)."))

            if "frame-ancestors" not in pol and "x-frame-options" not in norm:
                findings.append(Finding("CSP010", "MEDIUM", "frame-ancestors", "Missing both CSP 'frame-ancestors' and 'X-Frame-Options' clickjacking protection."))

    # Companion security headers
    hsts = norm.get("strict-transport-security", "")
    if not hsts or "max-age=" not in hsts.lower():
        findings.append(Finding("HDR001", "MEDIUM", "strict-transport-security", "Missing Strict-Transport-Security (HSTS) header."))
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
