#!/usr/bin/env python3
# Offline security baseline auditor for OpenVPN server.conf.
import argparse
import json
import re
import shlex
import sys
from pathlib import Path

WEAK_CIPHERS = {"bf-cbc", "des-cbc", "des-ede3-cbc", "rc2-cbc", "none", "cast5-cbc"}
WEAK_AUTH = {"md5", "sha1", "none"}

def strip_comment(line: str) -> str:
    in_sq = in_dq = False
    for i, ch in enumerate(line):
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
        elif ch in ("#", ";") and not in_sq and not in_dq:
            return line[:i]
    return line

def parse_openvpn(text: str):
    directives = {}
    in_block = None
    for raw in text.splitlines():
        s = raw.strip()
        if in_block is not None:
            if s.lower() == f"</{in_block}>":
                in_block = None
            continue
        m_open = re.match(r"^<([a-zA-Z0-9_-]+)>$", s)
        if m_open:
            tag = m_open.group(1).lower()
            directives.setdefault(tag, []).append("inline")
            in_block = tag
            continue
        clean = strip_comment(raw).strip()
        if not clean:
            continue
        try:
            parts = shlex.split(clean)
        except ValueError:
            parts = clean.split()
        if not parts:
            continue
        key = parts[0].lower()
        val = " ".join(parts[1:]) if len(parts) > 1 else "true"
        directives.setdefault(key, []).append(val)
    return directives

def audit_openvpn(text: str):
    d = parse_openvpn(text)
    findings = []

    ciphers_raw = d.get("data-ciphers", []) + d.get("data-ciphers-fallback", []) + d.get("ncp-ciphers", []) + d.get("cipher", [])
    if not ciphers_raw:
        findings.append({"id": "OVPN-001", "severity": "HIGH", "message": "未显式声明 data-ciphers（建议 AES-256-GCM:AES-128-GCM:CHACHA20-POLY1305）。"})
    else:
        for c_line in ciphers_raw:
            tokens = [t.strip().lower() for t in re.split(r"[:\s]+", c_line) if t.strip()]
            bad = [t for t in tokens if t in WEAK_CIPHERS]
            if bad:
                findings.append({"id": "OVPN-001", "severity": "CRITICAL", "message": f"检测到弱或空加密套件: {', '.join(bad)}（易受 Sweet32/明文攻击）。"})
                break

    if "auth" in d:
        for a in d["auth"]:
            if a.strip().lower() in WEAK_AUTH:
                findings.append({"id": "OVPN-002", "severity": "HIGH", "message": f"弱认证摘要算法 auth {a}（建议 SHA256 或 SHA512）。"})
                break

    if not any(k in d for k in ("tls-crypt", "tls-crypt-v2", "tls-auth")):
        findings.append({"id": "OVPN-003", "severity": "HIGH", "message": "未配置 tls-crypt 或 tls-auth 控制通道 HMAC 保护，易受 DoS 与端口指纹探测。"})

    tls_min = d.get("tls-version-min", [])
    if not tls_min:
        findings.append({"id": "OVPN-004", "severity": "MEDIUM", "message": "未显式锁定 tls-version-min 1.2 或 1.3。"})
    else:
        v = tls_min[-1].split()[0]
        try:
            if float(v) < 1.2:
                findings.append({"id": "OVPN-004", "severity": "HIGH", "message": f"tls-version-min {v} 允许过时 TLS 版本（须 >= 1.2）。"})
        except ValueError:
            findings.append({"id": "OVPN-004", "severity": "HIGH", "message": f"无法识别的 tls-version-min 值: {v}。"})

    users = [u.strip().lower() for u in d.get("user", [])]
    groups = [g.strip().lower() for g in d.get("group", [])]
    if not users or "root" in users or not groups or "root" in groups:
        findings.append({"id": "OVPN-005", "severity": "HIGH", "message": "未配置非 root 降权运行（建议 user nobody 与 group nogroup/nobody）。"})

    if "duplicate-cn" in d:
        findings.append({"id": "OVPN-006", "severity": "MEDIUM", "message": "启用了 duplicate-cn，允许同一客户端证书并发登录，破坏身份审计与单点吊销。"})

    if "script-security" in d:
        try:
            lvl = int(d["script-security"][-1].split()[0])
            if lvl >= 2:
                findings.append({"id": "OVPN-007", "severity": "HIGH", "message": f"script-security {lvl} 允许调用外部脚本/传递环境变量，存在命令注入放大面。"})
        except ValueError:
            pass

    return findings

def self_test():
    bad_cfg = """
    port 1194
    data-ciphers-fallback BF-CBC
    auth SHA1
    tls-version-min 1.0
    duplicate-cn
    script-security 3
    """
    good_cfg = """
    port 1194
    data-ciphers AES-256-GCM:CHACHA20-POLY1305
    auth SHA256
    tls-version-min 1.2 or-highest
    user nobody
    group nogroup
    <tls-crypt>
    -----BEGIN OpenVPN Static key V1-----
    duplicate-cn
    -----END OpenVPN Static key V1-----
    </tls-crypt>
    """
    b_res = audit_openvpn(bad_cfg)
    g_res = audit_openvpn(good_cfg)
    assert len(b_res) == 7, f"Expected 7 findings on bad_cfg, got {len(b_res)}: {b_res}"
    assert len(g_res) == 0, f"Expected 0 findings on good_cfg (inline tls-crypt), got {g_res}"
    print(f"OpenVPN auditor self-test PASS: bad={len(b_res)}, good={len(g_res)}, inline_xml_and_fallback=PASS")

def main():
    ap = argparse.ArgumentParser(description="OpenVPN server.conf offline security auditor")
    ap.add_argument("config", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.config:
        ap.error("Provide config path or --self-test")
    findings = audit_openvpn(Path(args.config).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(findings, indent=2, ensure_ascii=False))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings):
        sys.exit(1)

if __name__ == "__main__":
    main()
