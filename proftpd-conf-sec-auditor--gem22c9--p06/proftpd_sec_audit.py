#!/usr/bin/env python3
# Offline security baseline auditor for ProFTPD proftpd.conf.
import argparse
import json
import re
import sys
from pathlib import Path

WEAK_POS = {"sslv2", "sslv3", "tlsv1", "tlsv1.0", "tlsv1.1", "+sslv2", "+sslv3", "+tlsv1", "+tlsv1.0", "+tlsv1.1"}

def strip_comments(text: str) -> str:
    out = []
    for line in text.splitlines():
        in_q = False
        cut = len(line)
        for i, ch in enumerate(line):
            if ch == '"':
                in_q = not in_q
            elif ch == "#" and not in_q:
                cut = i
                break
        out.append(line[:cut])
    return "\n".join(out)

def audit_proftpd(text: str):
    clean = strip_comments(text)
    findings = []

    if re.search(r"<\s*Anonymous\b", clean, re.IGNORECASE):
        findings.append({"id": "PFT-001", "severity": "CRITICAL", "message": "检测到 <Anonymous> 匿名 FTP 登录块，易导致未授权读写或恶意文件分发。"})

    if re.search(r"^\s*RootLogin\s+on\b", clean, re.IGNORECASE | re.MULTILINE):
        findings.append({"id": "PFT-002", "severity": "CRITICAL", "message": "RootLogin on 允许 root 直接通过 FTP 登录。"})

    if not re.search(r"^\s*DefaultRoot\s+\S+", clean, re.IGNORECASE | re.MULTILINE):
        findings.append({"id": "PFT-003", "severity": "HIGH", "message": "未配置 DefaultRoot ~ chroot 隔离，登录用户可浏览系统目录。"})

    tls_on = bool(re.search(r"^\s*TLSEngine\s+on\b", clean, re.IGNORECASE | re.MULTILINE))
    tls_reqs = re.findall(r"^\s*TLSRequired\s+(\S+)", clean, re.IGNORECASE | re.MULTILINE)
    if not tls_on or not tls_reqs or tls_reqs[-1].lower() not in ("on", "ctrl+data", "auth+data"):
        findings.append({"id": "PFT-004", "severity": "CRITICAL", "message": "未强制开启 FTPS（须同时配置 TLSEngine on 与 TLSRequired on），凭据与文件可能明文传输。"})

    proto_matches = list(re.finditer(r"^\s*TLSProtocol\s+(.+)$", clean, re.IGNORECASE | re.MULTILINE))
    if proto_matches:
        for pm in proto_matches:
            toks = [t.strip().lower() for t in pm.group(1).split()]
            bad_pos = any(t in WEAK_POS for t in toks)
            bad_all = ("all" in toks) and not (
                ("-sslv2" in toks)
                and ("-sslv3" in toks)
                and ("-tlsv1" in toks or "-tlsv1.0" in toks)
                and ("-tlsv1.1" in toks)
            )
            if bad_pos or bad_all:
                findings.append({"id": "PFT-005", "severity": "HIGH", "message": f"TLSProtocol 允许过时协议: {pm.group(1).strip()}（建议仅 TLSv1.2 TLSv1.3）。"})
                break
    elif tls_on:
        findings.append({"id": "PFT-005", "severity": "MEDIUM", "message": "已启用 TLSEngine 但未显式限定 TLSProtocol TLSv1.2 TLSv1.3。"})

    idents = re.findall(r"^\s*ServerIdent\s+(\S+)", clean, re.IGNORECASE | re.MULTILINE)
    if not idents or idents[-1].lower() != "off":
        findings.append({"id": "PFT-006", "severity": "LOW", "message": "建议设置 ServerIdent off 以隐藏 ProFTPD 版本指纹。"})

    return findings

def self_test():
    bad_cfg = """
    ServerName "Test FTP"
    RootLogin on
    <Anonymous ~ftp>
      User ftp
    </Anonymous>
    TLSEngine on
    TLSProtocol TLSv1.2
    TLSProtocol ALL -SSLv2 -SSLv3
    TLSRequired off
    """
    good_cfg = """
    ServerName "Hardened FTP"
    ServerIdent off
    RootLogin off
    DefaultRoot ~
    TLSEngine on
    TLSRequired on
    TLSProtocol TLSv1.2 TLSv1.3
    """
    b_res = audit_proftpd(bad_cfg)
    g_res = audit_proftpd(good_cfg)
    assert len(b_res) == 6, f"Expected 6 findings on bad_cfg, got {len(b_res)}: {b_res}"
    assert len(g_res) == 0, f"Expected 0 findings on good_cfg, got {g_res}"
    print(f"ProFTPD auditor self-test PASS: bad={len(b_res)}, good={len(g_res)}, all_proto_negation=PASS")

def main():
    ap = argparse.ArgumentParser(description="ProFTPD proftpd.conf offline security auditor")
    ap.add_argument("config", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.config:
        ap.error("Provide config path or --self-test")
    findings = audit_proftpd(Path(args.config).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(findings, indent=2, ensure_ascii=False))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings):
        sys.exit(1)

if __name__ == "__main__":
    main()
