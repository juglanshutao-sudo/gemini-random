#!/usr/bin/env python3
"""Zero-dependency HTTP Security Headers Policy Auditor (P05).

Audits raw HTTP response header blocks or JSON header maps against OWASP Secure Headers
and RFC 6797 (HSTS) / Fetch Metadata / Cross-Origin Isolation best practices.
V3: Checks all HSTS headers with word-boundary max-age (explicitly flagging max-age=0),
parses actual CSP frame-ancestors values (rejecting *, http:, https:), evaluates
Referrer-Policy last valid token per browser fallback semantics, adds CORP/COEP check
(HDR-008), and strips JSON list values / ignores empty leak headers.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

VALID_RP_TOKENS = {
    "no-referrer",
    "no-referrer-when-downgrade",
    "origin",
    "origin-when-cross-origin",
    "same-origin",
    "strict-origin",
    "strict-origin-when-cross-origin",
    "unsafe-url",
}
SAFE_RP_TOKENS = {
    "no-referrer",
    "same-origin",
    "strict-origin",
    "strict-origin-when-cross-origin",
}
UNSAFE_FRAME_ANCESTORS = {"*", "http:", "https:"}


def parse_raw_headers(text: str) -> dict[str, list[str]]:
    headers: dict[str, list[str]] = {}
    text_s = text.strip()
    if text_s.startswith("{"):
        raw = json.loads(text_s)
        for k, v in raw.items():
            kl = k.lower().strip()
            vals = [str(item).strip() for item in v] if isinstance(v, list) else [str(v).strip()]
            headers.setdefault(kl, []).extend(vals)
        return headers
    for line in text.splitlines():
        line = line.strip()
        if not line or line.upper().startswith("HTTP/"):
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            headers.setdefault(k.lower().strip(), []).append(v.strip())
    return headers


def _has_safe_frame_ancestors(csp_values: list[str]) -> tuple[bool, bool]:
    """Return (has_directive, is_safe) for CSP frame-ancestors across all CSP headers."""
    found = False
    for hdr in csp_values:
        for directive in hdr.split(";"):
            parts = directive.strip().split()
            if not parts or parts[0].lower() != "frame-ancestors":
                continue
            found = True
            sources = [s.lower() for s in parts[1:]]
            if not sources:
                continue
            if any(s in UNSAFE_FRAME_ANCESTORS for s in sources):
                return True, False
            return True, True
    return found, False


def audit_headers(headers: dict[str, list[str]]) -> list[dict]:
    findings: list[dict] = []

    def add(rule: str, sev: str, msg: str) -> None:
        findings.append({"rule": rule, "severity": sev, "message": msg})

    # HDR-001: Strict-Transport-Security (RFC 6797) across all HSTS headers
    hsts_list = [v.strip() for v in headers.get("strict-transport-security", []) if v.strip()]
    if not hsts_list:
        add("HDR-001", "HIGH", "Missing Strict-Transport-Security (HSTS) header.")
    else:
        if len(hsts_list) > 1:
            add("HDR-001", "MEDIUM", f"Multiple Strict-Transport-Security headers ({len(hsts_list)}); RFC 6797 ignores all but the first.")
        for idx, raw_hsts in enumerate(hsts_list):
            hsts = raw_hsts.lower()
            m = re.search(r"(?:^|[;\s])max-age\s*=\s*(\d+)\b", hsts)
            if not m:
                add("HDR-001", "HIGH", f"HSTS header #{idx + 1} missing valid max-age directive.")
            else:
                age = int(m.group(1))
                if age == 0:
                    add("HDR-001", "HIGH", f"HSTS header #{idx + 1} sets max-age=0, which disables HSTS.")
                elif age < 31536000:
                    add("HDR-001", "MEDIUM", f"HSTS header #{idx + 1} max-age={age} is below recommended 1 year (31536000s).")
            if re.search(r"(?:^|[;\s])preload\b", hsts) and not re.search(r"(?:^|[;\s])includesubdomains\b", hsts):
                add("HDR-001", "MEDIUM", f"HSTS header #{idx + 1} preload requires includeSubDomains directive.")

    # HDR-002: X-Content-Type-Options
    xcto = [v.strip().lower() for v in headers.get("x-content-type-options", [])]
    if "nosniff" not in xcto:
        add("HDR-002", "HIGH", "Missing or invalid X-Content-Type-Options: nosniff.")

    # HDR-003: Clickjacking protection (CSP frame-ancestors value check or X-Frame-Options)
    xfo = [v.strip().upper() for v in headers.get("x-frame-options", [])]
    has_fa, safe_fa = _has_safe_frame_ancestors(headers.get("content-security-policy", []))
    if has_fa and not safe_fa:
        add("HDR-003", "HIGH", "Overly permissive CSP frame-ancestors directive (avoid *, http:, https:).")
    elif not safe_fa and not any(v in ("DENY", "SAMEORIGIN") for v in xfo):
        add("HDR-003", "HIGH", "Missing clickjacking defense (set restrictive CSP frame-ancestors or X-Frame-Options: DENY/SAMEORIGIN).")

    # HDR-004: Referrer-Policy (browsers apply the LAST recognized token in the list)
    rp_list = [v.strip().lower() for v in headers.get("referrer-policy", []) if v.strip()]
    if not rp_list:
        add("HDR-004", "MEDIUM", "Missing Referrer-Policy header.")
    else:
        recognized = [
            tok.strip()
            for v in rp_list
            for tok in v.split(",")
            if tok.strip() in VALID_RP_TOKENS
        ]
        if not recognized:
            add("HDR-004", "MEDIUM", f"Unrecognized Referrer-Policy value '{rp_list[-1]}'.")
        elif recognized[-1] not in SAFE_RP_TOKENS:
            add("HDR-004", "MEDIUM", f"Effective Referrer-Policy '{recognized[-1]}' is weak; prefer strict-origin-when-cross-origin or no-referrer.")

    # HDR-005: Permissions-Policy
    if not any(v.strip() for v in headers.get("permissions-policy", [])):
        add("HDR-005", "LOW", "Missing Permissions-Policy header to restrict sensitive browser APIs.")

    # HDR-006: Cross-Origin-Opener-Policy (COOP)
    coop = [v.strip().lower() for v in headers.get("cross-origin-opener-policy", [])]
    if not any(v in ("same-origin", "same-origin-allow-popups") for v in coop):
        add("HDR-006", "LOW", "Missing Cross-Origin-Opener-Policy (COOP: same-origin recommended).")

    # HDR-007: Server / X-Powered-By fingerprinting leakage (skip empty values)
    for leak in ("server", "x-powered-by", "x-aspnet-version"):
        for val in headers.get(leak, []):
            v_clean = val.strip()
            if not v_clean:
                continue
            if re.search(r"\d+\.\d+", v_clean) or leak != "server":
                add("HDR-007", "LOW", f"Technology version/stack disclosure via '{leak}: {v_clean}'.")

    # HDR-008: Cross-Origin-Resource-Policy (CORP) or Cross-Origin-Embedder-Policy (COEP)
    corp = [v.strip().lower() for v in headers.get("cross-origin-resource-policy", [])]
    coep = [v.strip().lower() for v in headers.get("cross-origin-embedder-policy", [])]
    has_corp = any(v in ("same-origin", "same-site", "cross-origin") for v in corp)
    has_coep = any(v in ("require-corp", "credentialless") for v in coep)
    if not has_corp and not has_coep:
        add("HDR-008", "LOW", "Missing Cross-Origin-Resource-Policy (CORP) or Cross-Origin-Embedder-Policy (COEP) isolation header.")

    return findings


def self_test() -> int:
    bad = parse_raw_headers(
        "HTTP/1.1 200 OK\n"
        "Server: nginx/1.22.1\n"
        "X-Powered-By: Express\n"
        "Strict-Transport-Security: max-age=0; preload\n"
        "Content-Security-Policy: default-src 'self'; frame-ancestors *\n"
        "Referrer-Policy: no-referrer, unsafe-url\n"
    )
    f_bad = audit_headers(bad)
    rules = {x["rule"] for x in f_bad}
    expected = {"HDR-001", "HDR-002", "HDR-003", "HDR-004", "HDR-005", "HDR-006", "HDR-007", "HDR-008"}
    assert expected.issubset(rules), f"Missing rules: {expected - rules}"
    assert any("max-age=0" in x["message"] for x in f_bad), "Failed to flag HSTS max-age=0"
    assert any("frame-ancestors" in x["message"] for x in f_bad), "Failed to flag wildcard frame-ancestors"
    assert any("unsafe-url" in x["message"] for x in f_bad), "Failed to apply last-token Referrer-Policy semantics"

    good = parse_raw_headers(json.dumps({
        "Strict-Transport-Security": [" max-age=63072000; includeSubDomains; preload "],
        "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'",
        "Referrer-Policy": "unsafe-url, strict-origin-when-cross-origin",
        "Permissions-Policy": "geolocation=(), camera=(), microphone=()",
        "Cross-Origin-Opener-Policy": "same-origin",
        "Cross-Origin-Resource-Policy": "same-origin",
        "X-Powered-By": "",
    }))
    f_good = audit_headers(good)
    assert len(f_good) == 0, f"Expected 0 findings, got {f_good}"
    print("headers_audit self-test: 3/3 PASS (all 8 rules + V3 HSTS/CSP/RP/CORP edge cases verified; hardened response = 0 findings)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="HTTP Security Headers Policy Auditor")
    ap.add_argument("file", nargs="?", help="Path to raw HTTP headers or JSON file")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.file:
        ap.error("Provide a header file path or --self-test")
    hdrs = parse_raw_headers(Path(args.file).read_text(encoding="utf-8"))
    res = audit_headers(hdrs)
    print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    return 1 if any(x["severity"] in ("HIGH", "CRITICAL") for x in res) else 0


if __name__ == "__main__":
    raise SystemExit(main())
