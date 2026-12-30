#!/usr/bin/env python3
"""vsftpd.conf FTP Server Security Hardening Auditor CLI (V3 hardened)."""
import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from typing import Dict, List, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str
    remediation: str


def parse_vsftpd_conf(text: str) -> Dict[str, Tuple[str, int]]:
    cfg: Dict[str, Tuple[str, int]] = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line or "=" not in line:
            continue
        k, v = line.split("=", 1)
        cfg[k.strip().lower()] = (v.strip(), lineno)
    return cfg


def is_yes(cfg: Dict[str, Tuple[str, int]], key: str, default: bool = False) -> Tuple[bool, int]:
    if key not in cfg:
        return default, 0
    val, ln = cfg[key]
    return val.upper() in ("YES", "TRUE", "1"), ln


def audit_vsftpd(text: str) -> List[Finding]:
    cfg = parse_vsftpd_conf(text)
    findings: List[Finding] = []

    anon, ln = is_yes(cfg, "anonymous_enable", default=True)
    if anon:
        findings.append(Finding("VSF-001", "HIGH", ln, "Anonymous FTP login is enabled (or defaults to YES).", "Set anonymous_enable=NO."))

    ssl_on, ln = is_yes(cfg, "ssl_enable", default=False)
    if not ssl_on:
        findings.append(Finding("VSF-002", "CRITICAL", ln, "TLS/SSL encryption is disabled (ssl_enable=NO/missing); credentials travel in plaintext.", "Set ssl_enable=YES and configure rsa_cert_file/rsa_private_key_file."))
    else:
        for proto, rid, dflt in [
            ("ssl_sslv2", "VSF-003", False),
            ("ssl_sslv3", "VSF-004", False),
            ("ssl_tlsv1", "VSF-005", True),
            ("ssl_tlsv1_1", "VSF-011", False),
        ]:
            en, pln = is_yes(cfg, proto, default=dflt)
            if en:
                findings.append(Finding(rid, "HIGH", pln, f"Legacy TLS/SSL protocol enabled via {proto}=YES (or default).", f"Set {proto}=NO and enforce TLS 1.2+."))
        tls12, ln12 = is_yes(cfg, "ssl_tlsv1_2", default=True)
        if not tls12:
            findings.append(Finding("VSF-012", "HIGH", ln12, "TLS 1.2 explicitly disabled (ssl_tlsv1_2=NO).", "Set ssl_tlsv1_2=YES."))
        fl, lnl = is_yes(cfg, "force_local_logins_ssl", default=True)
        fd, lnd = is_yes(cfg, "force_local_data_ssl", default=True)
        if not fl or not fd:
            findings.append(Finding("VSF-006", "HIGH", lnl or lnd, "Local logins or data channels are not forced over SSL/TLS.", "Set force_local_logins_ssl=YES and force_local_data_ssl=YES."))

    chroot, lnc = is_yes(cfg, "chroot_local_user", default=False)
    if not chroot:
        findings.append(Finding("VSF-007", "MEDIUM", lnc, "Local users are not chrooted to home directories (chroot_local_user=NO).", "Set chroot_local_user=YES."))
    wchroot, lnw = is_yes(cfg, "allow_writeable_chroot", default=False)
    if chroot and wchroot:
        findings.append(Finding("VSF-008", "MEDIUM", lnw, "Writable chroot root enabled (allow_writeable_chroot=YES) weakens jail isolation.", "Keep chroot root non-writable and use a writable subdirectory."))

    seccomp, lns = is_yes(cfg, "seccomp_sandbox", default=True)
    if not seccomp:
        findings.append(Finding("VSF-009", "MEDIUM", lns, "Seccomp kernel syscall sandbox explicitly disabled (seccomp_sandbox=NO).", "Remove seccomp_sandbox=NO or set seccomp_sandbox=YES."))

    if "local_umask" in cfg:
        uval, lnu = cfg["local_umask"]
        if not re.fullmatch(r"0?[0-7]{3}", uval):
            findings.append(Finding("VSF-010", "LOW", lnu, f"Invalid octal local_umask={uval}.", "Use a 3-digit octal mask such as 027 or 077."))
        else:
            mode = int(uval, 8)
            if (mode & 0o007) == 0:
                findings.append(Finding("VSF-010", "MEDIUM", lnu, f"Overly permissive local_umask={uval} grants world access to uploaded files.", "Set local_umask=027 or 077."))

    pasv_on, lnp = is_yes(cfg, "pasv_enable", default=False)
    if pasv_on and ("pasv_min_port" not in cfg or "pasv_max_port" not in cfg):
        findings.append(Finding("VSF-013", "LOW", lnp, "pasv_enable=YES without bounded pasv_min_port/pasv_max_port range.", "Set explicit pasv_min_port and pasv_max_port for firewall containment."))

    return findings


def run_self_test() -> None:
    bad_conf = """
anonymous_enable=YES
ssl_enable=YES
ssl_sslv2=YES
ssl_sslv3=YES
ssl_tlsv1=YES
ssl_tlsv1_1=YES
ssl_tlsv1_2=NO
force_local_logins_ssl=NO
chroot_local_user=YES
allow_writeable_chroot=YES
seccomp_sandbox=NO
local_umask=000
pasv_enable=YES
"""
    good_conf = """
anonymous_enable=NO
local_enable=YES
ssl_enable=YES # inline comment OK
ssl_sslv2=NO
ssl_sslv3=NO
ssl_tlsv1=NO
ssl_tlsv1_1=NO
ssl_tlsv1_2=YES
force_local_logins_ssl=YES
force_local_data_ssl=YES
chroot_local_user=YES
allow_writeable_chroot=NO
seccomp_sandbox=YES
local_umask=027 # safe umask
"""
    bf = audit_vsftpd(bad_conf)
    gf = audit_vsftpd(good_conf)
    assert len(bf) == 11, f"Expected 11 bad findings, got {len(bf)}: {[f.rule_id for f in bf]}"
    assert len(gf) == 0, f"Expected 0 good findings, got {len(gf)}: {gf}"
    assert any(f.rule_id == "VSF-010" for f in audit_vsftpd(good_conf + "\nlocal_umask=07777\n"))
    print(f"PASS vsftpd_auditor V3 self-test: bad={len(bf)}, good={len(gf)}, inline_comments_ok=True")


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit vsftpd.conf for security hardening.")
    ap.add_argument("file", nargs="?", help="Path to vsftpd.conf")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.file:
        ap.error("Provide a vsftpd.conf path or --self-test")
    with open(args.file, encoding="utf-8") as fh:
        findings = audit_vsftpd(fh.read())
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if (args.strict and findings) else 0


if __name__ == "__main__":
    sys.exit(main())
