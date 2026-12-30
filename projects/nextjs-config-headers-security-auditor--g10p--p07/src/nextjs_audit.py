"""Offline next.config.{js,mjs,ts} security auditor CLI."""
from __future__ import annotations
import argparse
import json
import pathlib
import re
import sys
from typing import Any, Dict, List


def strip_js_comments(src: str) -> str:
    out = []
    i, n = 0, len(src)
    in_str = None
    while i < n:
        ch = src[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(src[i + 1])
                i += 2
                continue
            if ch == in_str:
                in_str = None
            i += 1
        else:
            if ch in ("'", '"', "`"):
                in_str = ch
                out.append(ch)
                i += 1
            elif ch == "/" and i + 1 < n and src[i + 1] == "/":
                while i < n and src[i] != "\n":
                    i += 1
            elif ch == "/" and i + 1 < n and src[i + 1] == "*":
                i += 2
                while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                    i += 1
                i += 2
            else:
                out.append(ch)
                i += 1
    return "".join(out)


def audit_nextjs_config(raw_src: str) -> List[Dict[str, Any]]:
    src = strip_js_comments(raw_src)
    findings: List[Dict[str, Any]] = []

    # NXT001: dangerouslyAllowSVG: true without contentSecurityPolicy
    if re.search(r"\bdangerouslyAllowSVG\s*:\s*true\b", src):
        if not re.search(r"\bcontentSecurityPolicy\s*:", src):
            findings.append({"id": "NXT001", "severity": "CRITICAL", "message": "images.dangerouslyAllowSVG is true without images.contentSecurityPolicy sandbox."})

    # NXT002: wildcard remotePatterns hostname '**'
    if re.search(r"\bhostname\s*:\s*['\"]\*\*['\"]", src) or re.search(r"\bhostname\s*:\s*['\"]\*['\"]", src):
        findings.append({"id": "NXT002", "severity": "HIGH", "message": "images.remotePatterns allows wildcard hostname ('**' or '*'), enabling SSRF/image proxy abuse."})

    # NXT003: productionBrowserSourceMaps: true
    if re.search(r"\bproductionBrowserSourceMaps\s*:\s*true\b", src):
        findings.append({"id": "NXT003", "severity": "MEDIUM", "message": "productionBrowserSourceMaps is true; leaks original client source code in production."})

    # NXT004: poweredByHeader not disabled
    if not re.search(r"\bpoweredByHeader\s*:\s*false\b", src):
        findings.append({"id": "NXT004", "severity": "LOW", "message": "poweredByHeader is not set to false; exposes X-Powered-By: Next.js header."})

    # NXT005: ignoreBuildErrors / ignoreDuringBuilds
    if re.search(r"\bignoreBuildErrors\s*:\s*true\b", src) or re.search(r"\bignoreDuringBuilds\s*:\s*true\b", src):
        findings.append({"id": "NXT005", "severity": "MEDIUM", "message": "TypeScript/ESLint build error suppression enabled (ignoreBuildErrors/ignoreDuringBuilds: true)."})

    # NXT006: Missing security headers (CSP / HSTS / X-Frame-Options)
    has_csp = bool(re.search(r"Content-Security-Policy", src, re.I))
    has_hsts = bool(re.search(r"Strict-Transport-Security", src, re.I))
    if not (has_csp and has_hsts):
        findings.append({"id": "NXT006", "severity": "MEDIUM", "message": "headers() config missing Content-Security-Policy and/or Strict-Transport-Security."})

    # NXT007: Sensitive NEXT_PUBLIC_ secret exposure in env block
    if re.search(r"NEXT_PUBLIC_[A-Z0-9_]*(SECRET|TOKEN|PRIVATE_KEY|PASSWORD|API_KEY)", src):
        findings.append({"id": "NXT007", "severity": "CRITICAL", "message": "NEXT_PUBLIC_* variable name suggests secret/token exposure in client bundle."})

    return findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Offline Next.js config security auditor")
    ap.add_argument("config", type=pathlib.Path)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    findings = audit_nextjs_config(args.config.read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"file": str(args.config), "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
