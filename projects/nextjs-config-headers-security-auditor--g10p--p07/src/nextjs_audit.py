"""Offline next.config.{js,mjs,ts} security auditor CLI (V2 hardened)."""
from __future__ import annotations
import argparse
import json
import pathlib
import re
import sys
from typing import Any, Dict, List


def strip_js_comments(src: str) -> str:
    """Regex-literal and string-literal aware JS comment stripper."""
    out: List[str] = []
    i, n = 0, len(src)
    prev_sig = ""
    while i < n:
        ch = src[i]
        if ch in ("'", '"', "`"):
            q = ch
            out.append(ch)
            i += 1
            while i < n:
                c = src[i]
                out.append(c)
                if c == "\\" and i + 1 < n:
                    out.append(src[i + 1])
                    i += 2
                    continue
                i += 1
                if c == q:
                    break
            prev_sig = q
        elif ch == "/" and i + 1 < n and src[i + 1] == "/":
            while i < n and src[i] != "\n":
                i += 1
        elif ch == "/" and i + 1 < n and src[i + 1] == "*":
            i += 2
            while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                i += 1
            i += 2
        elif ch == "/" and prev_sig in ("", "(", "[", "{", ",", "=", ":", "!", "&", "|", "?", ";", "\n"):
            # Regex literal
            out.append(ch)
            i += 1
            in_cls = False
            while i < n:
                c = src[i]
                out.append(c)
                if c == "\\" and i + 1 < n:
                    out.append(src[i + 1])
                    i += 2
                    continue
                if c == "[":
                    in_cls = True
                elif c == "]":
                    in_cls = False
                elif c == "/" and not in_cls:
                    i += 1
                    break
                i += 1
            prev_sig = "/"
        else:
            out.append(ch)
            if not ch.isspace():
                prev_sig = ch
            i += 1
    return "".join(out)


def _extract_braced_block(src: str, key_pattern: str) -> str:
    m = re.search(key_pattern + r"\s*:\s*\{", src)
    if not m:
        return ""
    start = m.end() - 1
    depth = 0
    for i in range(start, len(src)):
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
            if depth == 0:
                return src[start : i + 1]
    return src[start:]


def audit_nextjs_config(raw_src: str) -> List[Dict[str, Any]]:
    src = strip_js_comments(raw_src)
    findings: List[Dict[str, Any]] = []

    # NXT001: images.dangerouslyAllowSVG scoped inside images block
    images_blk = _extract_braced_block(src, r"""(?:['"]?images['"]?)""")
    if re.search(r"""(?:['"]?dangerouslyAllowSVG['"]?)\s*:\s*true\b""", images_blk or src):
        if not re.search(r"""(?:['"]?contentSecurityPolicy['"]?)\s*:""", images_blk):
            findings.append({"id": "NXT001", "severity": "CRITICAL", "message": "images.dangerouslyAllowSVG is true without images.contentSecurityPolicy sandbox."})

    # NXT002: wildcard remotePatterns hostname '**' or '*' (supports single/double/backtick quotes)
    if re.search(r"""(?:['"]?hostname['"]?)\s*:\s*['"`]\*\*?['"`]""", src):
        findings.append({"id": "NXT002", "severity": "HIGH", "message": "images.remotePatterns allows wildcard hostname ('**' or '*')."})

    # NXT003: productionBrowserSourceMaps: true
    if re.search(r"""(?:['"]?productionBrowserSourceMaps['"]?)\s*:\s*true\b""", src):
        findings.append({"id": "NXT003", "severity": "MEDIUM", "message": "productionBrowserSourceMaps is true; leaks original client source code."})

    # NXT004: poweredByHeader not disabled
    if not re.search(r"""(?:['"]?poweredByHeader['"]?)\s*:\s*false\b""", src):
        findings.append({"id": "NXT004", "severity": "LOW", "message": "poweredByHeader is not set to false."})

    # NXT005: ignoreBuildErrors / ignoreDuringBuilds
    if re.search(r"""(?:['"]?ignoreBuildErrors['"]?)\s*:\s*true\b""", src) or re.search(r"""(?:['"]?ignoreDuringBuilds['"]?)\s*:\s*true\b""", src):
        findings.append({"id": "NXT005", "severity": "MEDIUM", "message": "TypeScript/ESLint build error suppression enabled."})

    # NXT006: Enforcing Content-Security-Policy (not Report-Only) AND HSTS with positive max-age
    has_enforcing_csp = bool(re.search(r"""['"`]Content-Security-Policy['"`]""", src, re.I))
    has_hsts = bool(re.search(r"""['"`]Strict-Transport-Security['"`]""", src, re.I))
    hsts_zero = bool(re.search(r"""Strict-Transport-Security[\s\S]{0,120}?max-age\s*=\s*0\b""", src, re.I))
    if not (has_enforcing_csp and has_hsts) or hsts_zero:
        findings.append({"id": "NXT006", "severity": "MEDIUM", "message": "Missing enforcing Content-Security-Policy and/or positive max-age Strict-Transport-Security."})

    # NXT007: Sensitive NEXT_PUBLIC_ secret exposure (case-insensitive)
    if re.search(r"NEXT_PUBLIC_[A-Za-z0-9_]*(SECRET|TOKEN|PRIVATE_KEY|PASSWORD|API_?KEY|CREDENTIAL)", src, re.I):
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
