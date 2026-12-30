#!/usr/bin/env python3
"""Debian/Ubuntu APT sources.list & DEB822 .sources supply-chain security auditor."""
from __future__ import annotations
import argparse
import ipaddress
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List
from urllib.parse import urlparse

@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str

TRUTHY = {"yes", "true", "1"}

def is_cleartext_remote(uri: str) -> bool:
    parsed = urlparse(uri.strip())
    if parsed.scheme.lower() not in ("http", "ftp"):
        return False
    host = (parsed.hostname or "").lower()
    if host == "localhost":
        return False
    try:
        return not ipaddress.ip_address(host).is_loopback
    except ValueError:
        return True

def is_legacy_keyring(path: str) -> bool:
    p = path.strip()
    if p.startswith("-----BEGIN PGP PUBLIC KEY BLOCK-----"):
        return False
    return p == "/etc/apt/trusted.gpg" or p.startswith("/etc/apt/trusted.gpg.d/") or not p.startswith("/")

def audit_oneline(lines: List[str]) -> List[Finding]:
    findings: List[Finding] = []
    for ln, raw in enumerate(lines, 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        m = re.match(r"^(deb|deb-src)\s+(?:\[([^\]]+)\]\s+)?(\S+)", line)
        if not m:
            continue
        opts_raw = m.group(2) or ""
        uri = m.group(3)
        opts: Dict[str, str] = {}
        for tok in opts_raw.split():
            if "=" in tok:
                k, v = tok.split("=", 1)
                opts[k.lower()] = v.strip()

        if opts.get("trusted", "").lower() in TRUTHY:
            findings.append(Finding("APT-001", "CRITICAL", ln, f"[trusted=yes] disables GPG verification for {uri}"))
        if opts.get("allow-insecure", "").lower() in TRUTHY or opts.get("allow-downgrade-to-insecure", "").lower() in TRUTHY:
            findings.append(Finding("APT-002", "CRITICAL", ln, f"[allow-insecure=yes] permits unauthenticated repo {uri}"))
        if is_cleartext_remote(uri):
            findings.append(Finding("APT-003", "HIGH", ln, f"Cleartext transport URI '{uri}' (prefer https://)"))
        signed_by = opts.get("signed-by", "")
        if not signed_by:
            findings.append(Finding("APT-004", "MEDIUM", ln, f"Missing [signed-by=...] keyring pinning for {uri}"))
        elif is_legacy_keyring(signed_by):
            findings.append(Finding("APT-005", "HIGH", ln, f"Unsafe signed-by path '{signed_by}' (use dedicated /usr/share/keyrings/*.gpg)"))
    return findings

def audit_deb822(lines: List[str]) -> List[Finding]:
    findings: List[Finding] = []
    stanzas: List[tuple[int, Dict[str, tuple[int, str]]]] = []
    cur: Dict[str, tuple[int, str]] = {}
    cur_start = 1
    last_key = ""
    for ln, raw in enumerate(lines, 1):
        if raw.lstrip().startswith("#"):
            continue
        if not raw.strip():
            if cur:
                stanzas.append((cur_start, cur))
                cur = {}
                last_key = ""
            continue
        if raw[0] in (" ", "\t") and last_key:
            prev_ln, prev_val = cur[last_key]
            cur[last_key] = (prev_ln, prev_val + "\n" + raw.strip())
            continue
        if ":" in raw:
            if not cur:
                cur_start = ln
            k, v = raw.split(":", 1)
            kl = k.strip().lower()
            cur[kl] = (ln, v.strip())
            last_key = kl
    if cur:
        stanzas.append((cur_start, cur))

    for start_ln, st in stanzas:
        if st.get("enabled", (0, "yes"))[1].lower() in ("no", "false", "0"):
            continue
        if "trusted" in st and st["trusted"][1].lower() in TRUTHY:
            findings.append(Finding("APT-001", "CRITICAL", st["trusted"][0], "DEB822 Trusted: yes disables GPG verification"))
        for badk in ("allow-insecure", "allow-downgrade-to-insecure"):
            if badk in st and st[badk][1].lower() in TRUTHY:
                findings.append(Finding("APT-002", "CRITICAL", st[badk][0], f"DEB822 {badk}: yes permits unauthenticated metadata"))
        if "uris" in st:
            uln, uval = st["uris"]
            for u in uval.split():
                if is_cleartext_remote(u):
                    findings.append(Finding("APT-003", "HIGH", uln, f"Cleartext DEB822 URI '{u}' (prefer https://)"))
        if "signed-by" not in st or not st["signed-by"][1].strip():
            findings.append(Finding("APT-004", "MEDIUM", start_ln, "DEB822 stanza missing Signed-By keyring"))
        else:
            sln, sval = st["signed-by"]
            if is_legacy_keyring(sval):
                findings.append(Finding("APT-005", "HIGH", sln, f"DEB822 Signed-By references unsafe/legacy keyring '{sval.splitlines()[0]}'"))
    return findings

def audit_apt_text(text: str) -> List[Finding]:
    lines = text.splitlines()
    if any(re.match(r"^(Types|URIs)\s*:", l, re.IGNORECASE) for l in lines):
        return audit_deb822(lines)
    return audit_oneline(lines)

def run_self_test() -> int:
    good_one = "deb [arch=amd64 signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] https://deb.debian.org/debian bookworm main\n"
    assert audit_apt_text(good_one) == [], f"Unexpected findings: {audit_apt_text(good_one)}"

    # Adversarial userinfo bypass http://127.0.0.1@evil.com/ + legacy trusted.gpg.d
    bad_one = """
    deb [trusted=true allow-insecure=1] http://127.0.0.1@evil.example.com/debian bookworm main
    deb [signed-by=/etc/apt/trusted.gpg.d/legacy.gpg] https://mirror.example.org/ubuntu noble main
    """
    ids = {f.rule_id for f in audit_apt_text(bad_one)}
    assert {"APT-001", "APT-002", "APT-003", "APT-004", "APT-005"}.issubset(ids), f"Missing rules: {ids}"

    good_822 = """
Types: deb
URIs: https://deb.debian.org/debian
Suites: bookworm
Components: main
Signed-By: /usr/share/keyrings/debian-archive-keyring.gpg
"""
    assert audit_apt_text(good_822) == [], f"Unexpected DEB822 findings: {audit_apt_text(good_822)}"

    bad_822 = """
Types: deb
URIs: http://archive.example.com/ubuntu
Suites: noble
Trusted: yes
Allow-Insecure: yes
"""
    ids822 = {f.rule_id for f in audit_apt_text(bad_822)}
    assert {"APT-001", "APT-002", "APT-003", "APT-004"}.issubset(ids822), f"Missing DEB822 rules: {ids822}"

    print("SELF-TEST PASSED: 4/4 APT sources.list & DEB822 scenarios (incl. userinfo bypass & trusted.gpg.d) verified.")
    return 0

def main() -> int:
    ap = argparse.ArgumentParser(description="Debian/Ubuntu APT sources supply-chain security auditor")
    ap.add_argument("file", nargs="?", help="Path to sources.list or .sources file")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in test suite")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.file:
        ap.error("Provide an APT sources file or --self-test")
    findings = audit_apt_text(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
        if not findings:
            print("PASS: 0 findings.")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0

if __name__ == "__main__":
    sys.exit(main())
