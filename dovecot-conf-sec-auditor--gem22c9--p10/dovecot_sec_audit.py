#!/usr/bin/env python3
# Offline security baseline auditor for Dovecot dovecot.conf.
import argparse
import json
import re
import sys
from pathlib import Path

def strip_comments(text: str) -> str:
    out = []
    for line in text.splitlines():
        in_q = False
        cut = len(line)
        for i, ch in enumerate(line):
            if ch in ('"', "'"):
                in_q = not in_q
            elif ch == "#" and not in_q:
                cut = i
                break
        out.append(line[:cut])
    return "\n".join(out)

def extract_named_blocks(text: str, prefix_regex: str):
    blocks = []
    for m in re.finditer(prefix_regex, text, re.IGNORECASE):
        brace_start = text.find("{", m.end() - 1)
        if brace_start == -1:
            continue
        depth = 0
        end = -1
        for i in range(brace_start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    end = i
                    break
        if end != -1:
            blocks.append((m.group(1).lower(), text[brace_start + 1:end]))
    return blocks

def audit_dovecot(text: str):
    clean = strip_comments(text)
    findings = []

    top_kv = {}
    depth = 0
    for line in clean.splitlines():
        s = line.strip()
        if depth == 0 and "=" in s and not s.endswith("{"):
            k, v = s.split("=", 1)
            top_kv[k.strip().lower()] = v.strip()
        depth += s.count("{") - s.count("}")

    def last_val(key: str):
        return top_kv.get(key.lower())

    ssl_v = (last_val("ssl") or "").lower()
    if ssl_v != "required":
        sev = "CRITICAL" if ssl_v == "no" else "HIGH"
        findings.append({"id": "DOV-001", "severity": sev, "message": f"ssl = {ssl_v or '(未设置)'}，生产环境须设为 ssl = required 强制加密。"})

    dpa = (last_val("disable_plaintext_auth") or "yes").lower()
    if dpa != "yes":
        findings.append({"id": "DOV-002", "severity": "CRITICAL", "message": "disable_plaintext_auth = no 允许非加密通道明文认证凭据。"})

    smp = (last_val("ssl_min_protocol") or "").upper()
    if not smp:
        findings.append({"id": "DOV-003", "severity": "MEDIUM", "message": "未显式配置 ssl_min_protocol = TLSv1.2。"})
    elif smp in ("SSLV2", "SSLV3", "TLSV1", "TLSV1.0", "TLSV1.1"):
        findings.append({"id": "DOV-003", "severity": "HIGH", "message": f"ssl_min_protocol = {smp} 允许已废弃 TLS/SSL 协议版本。"})

    if not last_val("ssl_cert") or not last_val("ssl_key"):
        findings.append({"id": "DOV-004", "severity": "HIGH", "message": "缺少 ssl_cert 或 ssl_key 证书配置。"})

    # Balanced block check for plaintext imap/pop3 listeners (default port 143/110 if port omitted)
    for lname, body in extract_named_blocks(clean, r"inet_listener\s+(imap|pop3)\s*\{"):
        port_ms = re.findall(r"\bport\s*=\s*(\d+)", body, re.IGNORECASE)
        ssl_ms = re.findall(r"\bssl\s*=\s*(\S+)", body, re.IGNORECASE)
        port = int(port_ms[-1]) if port_ms else (143 if lname == "imap" else 110)
        listener_ssl = ssl_ms[-1].lower() if ssl_ms else "no"
        if port != 0 and listener_ssl != "yes":
            findings.append({"id": "DOV-005", "severity": "HIGH", "message": f"检测到明文 inet_listener {lname}（port={port}）未关闭（建议 port = 0 并仅开放 imaps 993 / pop3s 995）。"})
            break

    am = (last_val("auth_mechanisms") or "").lower()
    if re.search(r"\banonymous\b", am):
        findings.append({"id": "DOV-006", "severity": "CRITICAL", "message": f"auth_mechanisms 包含 anonymous 匿名机制: {am}。"})

    return findings

def self_test():
    bad_cfg = """
    ssl = no
    disable_plaintext_auth = no
    ssl_min_protocol = SSLv2
    auth_mechanisms = plain login anonymous
    service imap-login {
      inet_listener imap {
        nested { foo = bar }
        address = 0.0.0.0
      }
    }
    """
    good_cfg = """
    ssl = required
    disable_plaintext_auth = yes
    ssl_min_protocol = TLSv1.3
    ssl_cert = </etc/dovecot/cert.pem
    ssl_key = </etc/dovecot/privkey.pem
    auth_mechanisms = plain login
    service imap-login {
      inet_listener imap {
        port = 0
      }
      inet_listener imaps {
        port = 993
        ssl = yes
      }
    }
    """
    b_res = audit_dovecot(bad_cfg)
    g_res = audit_dovecot(good_cfg)
    assert len(b_res) == 6, f"Expected 6 findings on bad_cfg, got {len(b_res)}: {b_res}"
    assert len(g_res) == 0, f"Expected 0 findings on good_cfg, got {g_res}"
    print(f"Dovecot auditor self-test PASS: bad={len(b_res)}, good={len(g_res)}, nested_braces_and_default_port=PASS")

def main():
    ap = argparse.ArgumentParser(description="Dovecot dovecot.conf offline security auditor")
    ap.add_argument("config", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.config:
        ap.error("Provide config path or --self-test")
    findings = audit_dovecot(Path(args.config).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(findings, indent=2, ensure_ascii=False))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings):
        sys.exit(1)

if __name__ == "__main__":
    main()
