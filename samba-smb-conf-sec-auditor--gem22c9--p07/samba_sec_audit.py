#!/usr/bin/env python3
# Offline security baseline auditor for Samba smb.conf.
import argparse
import json
import re
import sys
from pathlib import Path

def strip_inline_comment(line: str) -> str:
    in_sq = in_dq = False
    for i, ch in enumerate(line):
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
        elif ch in ("#", ";") and not in_sq and not in_dq:
            return line[:i]
    return line

def parse_smb_conf(text: str):
    sections = {"global": {}}
    cur = "global"
    for raw in text.splitlines():
        line = strip_inline_comment(raw).strip()
        if not line:
            continue
        m_sec = re.match(r"^\[([^\]]+)\]$", line)
        if m_sec:
            cur = m_sec.group(1).strip().lower()
            sections.setdefault(cur, {})
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            key = " ".join(k.strip().lower().split())
            sections[cur][key] = v.strip()
    return sections

def is_yes(val: str) -> bool:
    return val.strip().lower() in ("yes", "true", "1")

def audit_smb(text: str):
    secs = parse_smb_conf(text)
    g = secs.get("global", {})
    findings = []

    min_proto = g.get("server min protocol", g.get("min protocol", "")).upper()
    if not min_proto or min_proto in ("NT1", "LANMAN1", "LANMAN2", "CORE", "COREPLUS"):
        findings.append({"id": "SMB-001", "severity": "CRITICAL", "message": f"server min protocol={min_proto or '(未设置)'} 可能允许不安全的 SMBv1/NT1（建议 SMB2_10 或 SMB3）。"})

    signing = g.get("server signing", "").lower()
    if signing not in ("mandatory", "required"):
        findings.append({"id": "SMB-002", "severity": "HIGH", "message": f"server signing={signing or '(未设置)'} 未设为 mandatory，易受 NTLM 中继攻击。"})

    enc = g.get("smb encrypt", "").lower()
    if enc not in ("required", "mandatory"):
        findings.append({"id": "SMB-003", "severity": "HIGH", "message": f"smb encrypt={enc or '(未设置)'} 未设为 required，共享传输缺少端到端加密。"})

    if g.get("map to guest", "never").lower() != "never":
        findings.append({"id": "SMB-004", "severity": "HIGH", "message": f"global map to guest = {g.get('map to guest')} 允许认证失败用户回退为匿名访客。"})

    for sname, sdict in secs.items():
        if sname == "global":
            continue
        guest = (
            is_yes(sdict.get("guest ok", "no"))
            or is_yes(sdict.get("public", "no"))
            or is_yes(sdict.get("guest only", "no"))
            or is_yes(sdict.get("only guest", "no"))
        )
        writable = is_yes(sdict.get("writable", sdict.get("writeable", "no"))) or (sdict.get("read only", "yes").lower() in ("no", "false", "0"))
        if guest and writable:
            findings.append({"id": "SMB-005", "severity": "CRITICAL", "message": f"共享 [{sname}] 同时开启匿名访客（guest ok/guest only）与可写权限，存在匿名写入/勒索投毒风险。"})
        elif guest:
            findings.append({"id": "SMB-005", "severity": "HIGH", "message": f"共享 [{sname}] 开启匿名访问 (guest ok / guest only = yes)。"})

        wide = is_yes(sdict.get("wide links", g.get("wide links", "no")))
        follow = is_yes(sdict.get("follow symlinks", g.get("follow symlinks", "yes")))
        if wide and follow:
            findings.append({"id": "SMB-006", "severity": "CRITICAL", "message": f"共享 [{sname}] 同时启用 wide links 与 follow symlinks，存在共享目录逃逸漏洞（Symlink Traversal）。"})

    return findings

def self_test():
    bad_cfg = """
    [global]
      server min protocol = NT1
      server signing = auto
      smb encrypt = disabled
      map to guest = Bad User

    [public_drop]
      path = /srv/samba/drop
      guest only = yes
      read only = no
      wide links = yes
      follow symlinks = yes
    """
    good_cfg = """
    [global]
      server min protocol = SMB3 # disable SMBv1
      server signing = mandatory ; enforce signing
      smb encrypt = required # end-to-end encryption
      map to guest = Never ; no guest fallback

    [finance]
      path = /srv/samba/finance
      guest ok = no
      read only = yes
      wide links = no
    """
    b_res = audit_smb(bad_cfg)
    g_res = audit_smb(good_cfg)
    assert len(b_res) == 6, f"Expected 6 findings on bad_cfg, got {len(b_res)}: {b_res}"
    assert len(g_res) == 0, f"Expected 0 findings on good_cfg (inline comments), got {g_res}"
    print(f"Samba auditor self-test PASS: bad={len(b_res)}, good={len(g_res)}, inline_comments_and_guest_only=PASS")

def main():
    ap = argparse.ArgumentParser(description="Samba smb.conf offline security auditor")
    ap.add_argument("config", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.config:
        ap.error("Provide config path or --self-test")
    findings = audit_smb(Path(args.config).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(findings, indent=2, ensure_ascii=False))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings):
        sys.exit(1)

if __name__ == "__main__":
    main()
