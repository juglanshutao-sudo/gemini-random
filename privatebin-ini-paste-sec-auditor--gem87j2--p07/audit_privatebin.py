#!/usr/bin/env python3
"""
P07: PrivateBin Self-Hosted Encrypted Pastebin (conf.php INI) Security Auditor
Batch: 20270101-gem-87j2 (gem87j2)
"""
import argparse, configparser, json, re, sys
from pathlib import Path
from urllib.parse import urlparse

LOOPBACK = {"localhost", "127.0.0.1", "::1"}


def parse_privatebin_ini(text: str) -> configparser.ConfigParser:
    # Strip PHP wrapper lines (e.g., ;<?php http_response_code(403); /* and */)
    lines = []
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("<?php") or s.startswith(";<?php") or s in {"*/", "?>"}:
            continue
        lines.append(ln)
    cp = configparser.ConfigParser(interpolation=None)
    cp.read_string("\n".join(lines))
    return cp


def _get(cp, sec, key, default=""):
    if not cp.has_option(sec, key):
        return default
    v = cp.get(sec, key).strip()
    if v and v[0] in ("'", '"'):
        q = v[0]
        end_q = v.find(q, 1)
        return v[1:end_q] if end_q != -1 else v[1:]
    for sep in (";", "#"):
        if sep in v:
            v = v.split(sep, 1)[0].strip()
    return v


def audit_ini(cp: configparser.ConfigParser) -> list:
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    # 1. Missing or unsafe CSP header
    csp = _get(cp, "main", "cspheader", "default-src 'none'")
    csp_l = csp.lower()
    if not csp_l or "'unsafe-inline'" in csp_l or "'unsafe-eval'" in csp_l:
        add("PBIN-WEAK-CSP", "HIGH", "cspheader is empty or allows unsafe-inline/unsafe-eval.",
            "Keep PrivateBin's strict default CSP without unsafe-inline/unsafe-eval.")

    # 2. Legacy ZeroBin compatibility enabled
    if _get(cp, "main", "zerobincompatibility", "false").lower() in {"true", "1"}:
        add("PBIN-ZEROBIN-COMPAT", "MEDIUM", "zerobincompatibility=true weakens cipher/format defaults for legacy clients.",
            "Set zerobincompatibility = false.")

    # 3. Excessive paste size limit (> 20 MB DoS risk)
    try:
        sz = int(_get(cp, "main", "sizelimit", "10485760"))
        if sz > 20 * 1024 * 1024 or sz <= 0:
            add("PBIN-HUGE-SIZELIMIT", "MEDIUM", f"sizelimit={sz} bytes exceeds 20 MB (storage/memory DoS risk).",
                "Set sizelimit <= 10485760 (10 MB).")
    except ValueError:
        add("PBIN-INVALID-SIZELIMIT", "LOW", "sizelimit is not a valid integer.", "Set sizelimit in bytes.")

    # 4. Rate limiting disabled (traffic.limit == 0)
    try:
        lim = int(_get(cp, "traffic", "limit", "10"))
        if lim <= 0:
            add("PBIN-NO-RATELIMIT", "HIGH", f"traffic.limit={lim} disables paste creation rate-limiting.",
                "Set [traffic] limit = 10 (seconds between posts per IP).")
    except ValueError:
        add("PBIN-INVALID-RATELIMIT", "LOW", "traffic.limit is not an integer.", "Set [traffic] limit = 10.")

    # 5. Plaintext HTTP basepath on non-loopback host
    bp = _get(cp, "main", "basepath", "")
    if bp:
        u = urlparse(bp)
        if u.scheme == "http" and (u.hostname or "").lower() not in LOOPBACK:
            add("PBIN-HTTP-BASEPATH", "CRITICAL", f"basepath='{bp}' uses plaintext HTTP, breaking WebCrypto / enabling MITM JS tampering.",
                "Serve PrivateBin strictly over HTTPS and update basepath.")

    # 6. Default expiration set to 'never'
    if _get(cp, "expire", "default", "1week").lower() == "never":
        add("PBIN-EXPIRE-NEVER", "MEDIUM", "expire.default='never' retains encrypted pastes indefinitely by default.",
            "Set [expire] default = '1week' or '1day'.")

    # 7. Weak DB password in [model_options] when using SQL DSN
    dsn = _get(cp, "model_options", "dsn", "")
    if dsn and any(dsn.lower().startswith(p) for p in ("mysql:", "pgsql:")):
        pw = _get(cp, "model_options", "pwd", "")
        if len(pw) < 12 or pw.lower() in {"", "changeme", "password", "privatebin"}:
            add("PBIN-WEAK-DB-PASS", "CRITICAL", "SQL model_options.pwd is missing, weak, or < 12 chars.",
                "Use a >= 16-char random database password.")
    return findings


def self_test() -> int:
    insecure = """<?php http_response_code(403); /*
[main]
basepath = "http://paste.example.com/" # inline comment
cspheader = "default-src 'self' 'unsafe-inline'"
zerobincompatibility = true
sizelimit = 104857600 ; 100MB

[expire]
default = "never"

[traffic]
limit = 0

[model_options]
dsn = "pgsql:host=db;dbname=privatebin"
pwd = "password"
*/"""
    hardened = """<?php http_response_code(403); /*
[main]
basepath = "https://paste.example.com/"
cspheader = "default-src 'none'; base-uri 'self'; form-action 'none'; manifest-src 'self'; connect-src * blob:; script-src 'self' 'wasm-unsafe-eval'; style-src 'self'; font-src 'self'; frame-ancestors 'none'; img-src 'self' data: blob:; media-src blob:; object-src blob:; sandbox allow-same-origin allow-scripts allow-forms allow-popups allow-modals allow-downloads"
zerobincompatibility = false
sizelimit = 10485760

[expire]
default = "1week"

[traffic]
limit = 10

[model_options]
dsn = "pgsql:host=db;dbname=privatebin"
pwd = "K9xR4mQ7vL2pZ8wN5yB3"
*/"""
    fb = audit_ini(parse_privatebin_ini(insecure))
    fg = audit_ini(parse_privatebin_ini(hardened))
    assert len(fb) == 7, f"Expected 7, got {len(fb)}: {[x['id'] for x in fb]}"
    assert len(fg) == 0, f"Expected 0, got {len(fg)}: {[x['id'] for x in fg]}"
    print(f"PRIVATEBIN SELF-TEST PASS: insecure={len(fb)}, hardened={len(fg)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="PrivateBin conf.php INI Security Auditor")
    ap.add_argument("conf_file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test: sys.exit(self_test())
    if not args.conf_file: ap.error("Provide conf.php path or --self-test")
    try:
        cp = parse_privatebin_ini(Path(args.conf_file).read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr); sys.exit(2)
    findings = audit_ini(cp)
    print(json.dumps(findings, indent=2) if args.json else "\n".join(f"[{f['severity']}] {f['id']}: {f['message']}" for f in findings))
    sys.exit(1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0)

if __name__ == "__main__":
    main()
