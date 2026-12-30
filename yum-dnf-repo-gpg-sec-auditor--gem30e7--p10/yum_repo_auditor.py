#!/usr/bin/env python3
"""RHEL/Fedora /etc/yum.repos.d/*.repo GPG & TLS security auditor."""
from __future__ import annotations
import argparse
import ipaddress
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.parse import urlparse

@dataclass
class Finding:
    rule_id: str
    severity: str
    repo: str
    line: int
    message: str

FALSY = {"0", "false", "no", "off"}

def strip_inline_comment(line: str) -> str:
    s = line.strip()
    if not s or s.startswith("#") or s.startswith(";"):
        return ""
    m = re.search(r"\s+[#;]", s)
    return s[: m.start()].strip() if m else s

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

def audit_yum_repo_text(text: str, include_disabled: bool = False) -> List[Finding]:
    findings: List[Finding] = []
    sections: List[Tuple[str, int, Dict[str, Tuple[int, str]]]] = []
    cur_name = None
    cur_line = 0
    cur_kv: Dict[str, Tuple[int, str]] = {}
    last_key = ""

    for ln, raw in enumerate(text.splitlines(), 1):
        # Indented multi-line continuation (valid yum/dnf syntax for baseurl/gpgkey)
        if cur_name is not None and raw and raw[0] in (" ", "\t") and "=" not in raw and not raw.lstrip().startswith(("#", ";", "[")):
            cont = strip_inline_comment(raw)
            if cont and last_key:
                prev_ln, prev_val = cur_kv[last_key]
                cur_kv[last_key] = (prev_ln, prev_val + " " + cont)
            continue

        line = strip_inline_comment(raw)
        if not line:
            continue
        m = re.match(r"^\[([^\]]+)\]$", line)
        if m:
            if cur_name is not None:
                sections.append((cur_name, cur_line, cur_kv))
            cur_name = m.group(1).strip()
            cur_line = ln
            cur_kv = {}
            last_key = ""
            continue
        if cur_name is not None and "=" in line:
            k, v = line.split("=", 1)
            kl = k.strip().lower()
            cur_kv[kl] = (ln, v.strip())  # last-wins per section
            last_key = kl
    if cur_name is not None:
        sections.append((cur_name, cur_line, cur_kv))

    for name, sec_ln, kv in sections:
        enabled = kv.get("enabled", (sec_ln, "1"))[1].lower()
        if not include_disabled and enabled in FALSY:
            continue

        gpg_ln, gpg_val = kv.get("gpgcheck", (sec_ln, "0"))
        if gpg_val.lower() in FALSY:
            findings.append(Finding(
                "YUM-001", "CRITICAL", name, gpg_ln,
                f"Repository [{name}] has gpgcheck={gpg_val} (RPM package signature verification disabled)"
            ))
        else:
            if "gpgkey" not in kv or not kv["gpgkey"][1].strip():
                findings.append(Finding(
                    "YUM-005", "MEDIUM", name, sec_ln,
                    f"Repository [{name}] enables gpgcheck=1 without specifying gpgkey="
                ))
            else:
                kln, kval = kv["gpgkey"]
                for u in re.split(r"[\s,]+", kval):
                    if u and is_cleartext_remote(u):
                        findings.append(Finding(
                            "YUM-005", "HIGH", name, kln,
                            f"Repository [{name}] fetches gpgkey over cleartext URI '{u}'"
                        ))

        rgpg_ln, rgpg_val = kv.get("repo_gpgcheck", (sec_ln, "0"))
        if rgpg_val.lower() in FALSY:
            findings.append(Finding(
                "YUM-002", "HIGH", name, rgpg_ln,
                f"Repository [{name}] lacks repo_gpgcheck=1 (repomd.xml metadata not GPG-verified)"
            ))

        if "sslverify" in kv and kv["sslverify"][1].lower() in FALSY:
            findings.append(Finding(
                "YUM-003", "CRITICAL", name, kv["sslverify"][0],
                f"Repository [{name}] sets sslverify={kv['sslverify'][1]} (TLS certificate verification disabled)"
            ))

        for url_key in ("baseurl", "mirrorlist", "metalink"):
            if url_key in kv:
                uln, uval = kv[url_key]
                for u in re.split(r"[\s,]+", uval):
                    if u and is_cleartext_remote(u):
                        findings.append(Finding(
                            "YUM-004", "HIGH", name, uln,
                            f"Repository [{name}] {url_key} uses cleartext URI '{u}'"
                        ))
    return findings

def run_self_test() -> int:
    good = """
[appstream] # primary repo
name=Hardened AppStream
baseurl=https://cdn.example.com/rhel9/appstream
enabled=1
gpgcheck=1
repo_gpgcheck=1
sslverify=1
gpgkey=file:///etc/pki/rpm-gpg/RPM-GPG-KEY-redhat-release

[disabled-legacy]
baseurl=http://old.example.com/repo
enabled=0 # disabled
gpgcheck=0
"""
    assert audit_yum_repo_text(good) == [], f"Unexpected findings: {audit_yum_repo_text(good)}"

    # Adversarial inline comments + multi-line baseurl continuation + userinfo bypass
    bad = """
[insecure-thirdparty]
baseurl=https://ok.example.com/el9
    http://127.0.0.1@evil.example.com/el9
enabled=1
gpgcheck=0 # temp disabled
repo_gpgcheck=0 ; off
sslverify=0 # self-signed

[missing-key]
baseurl=https://repo.example.org/el9
gpgcheck=1
repo_gpgcheck=1
"""
    f_bad = audit_yum_repo_text(bad)
    ids = {f.rule_id for f in f_bad}
    assert {"YUM-001", "YUM-002", "YUM-003", "YUM-004", "YUM-005"}.issubset(ids), f"Missing rules: {ids}"

    last_wins = """
[override]
baseurl=https://repo.example.org/el9
gpgcheck=1
repo_gpgcheck=1
gpgkey=file:///etc/pki/rpm-gpg/KEY
gpgcheck=0
"""
    assert any(f.rule_id == "YUM-001" for f in audit_yum_repo_text(last_wins)), "Last-wins gpgcheck=0 missed"

    print("SELF-TEST PASSED: 3/3 yum/dnf repo scenarios (incl. inline comments, multi-line baseurl & userinfo bypass) verified.")
    return 0

def main() -> int:
    ap = argparse.ArgumentParser(description="RHEL/Fedora yum/dnf .repo GPG & TLS security auditor")
    ap.add_argument("file", nargs="?", help="Path to .repo file")
    ap.add_argument("--include-disabled", action="store_true", help="Also audit enabled=0 repos")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in test suite")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.file:
        ap.error("Provide a .repo file or --self-test")
    findings = audit_yum_repo_text(Path(args.file).read_text(encoding="utf-8"), include_disabled=args.include_disabled)
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} [{f.repo}] (line {f.line}): {f.message}")
        if not findings:
            print("PASS: 0 findings.")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0

if __name__ == "__main__":
    sys.exit(main())
