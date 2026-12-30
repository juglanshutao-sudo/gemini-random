#!/usr/bin/env python3
"""Offline Varnish VCL Security Auditor CLI (rules VAR-001 to VAR-006, V3 string-aware lexer)."""
import argparse, ipaddress, json, re

def strip_comments_vcl(text: str) -> str:
    """Single-pass lexer stripping /*...*/, //, # comments while preserving strings."""
    out = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        # Long string {" ... "}
        if text[i:i+2] == '{"':
            j = text.find('"}', i + 2)
            end = n if j == -1 else j + 2
            out.append(text[i:end])
            i = end
        elif ch == '"':
            j = i + 1
            while j < n:
                if text[j] == '\\' and j + 1 < n:
                    j += 2
                elif text[j] == '"':
                    j += 1
                    break
                else:
                    j += 1
            out.append(text[i:j])
            i = j
        elif text[i:i+2] == '/*':
            j = text.find('*/', i + 2)
            i = n if j == -1 else j + 2
            out.append(' ')
        elif ch == '#' or text[i:i+2] == '//':
            j = text.find('\n', i)
            i = n if j == -1 else j
        else:
            out.append(ch)
            i += 1
    return "".join(out)

def extract_blocks(text: str, keyword: str):
    """Extract top-level blocks while ignoring braces inside string literals."""
    blocks = []
    pattern = re.compile(rf"\b{keyword}\s+([A-Za-z0-9_.-]+)\s*\{{")
    n = len(text)
    for m in pattern.finditer(text):
        name = m.group(1)
        idx = m.end()
        depth = 1
        while idx < n and depth > 0:
            if text[idx:idx+2] == '{"':
                j = text.find('"}', idx + 2)
                idx = n if j == -1 else j + 2
            elif text[idx] == '"':
                idx += 1
                while idx < n:
                    if text[idx] == '\\' and idx + 1 < n:
                        idx += 2
                    elif text[idx] == '"':
                        idx += 1
                        break
                    else:
                        idx += 1
            elif text[idx] == '{':
                depth += 1
                idx += 1
            elif text[idx] == '}':
                depth -= 1
                idx += 1
            else:
                idx += 1
        blocks.append((name, text[m.end():idx - 1]))
    return blocks

def extract_if_body(text: str, start_idx: int) -> str:
    idx = text.find('{', start_idx)
    if idx == -1:
        return ""
    idx += 1
    depth = 1
    n = len(text)
    begin = idx
    while idx < n and depth > 0:
        if text[idx] == '"':
            idx += 1
            while idx < n and text[idx] != '"':
                idx += 2 if text[idx] == '\\' else 1
            idx += 1
        elif text[idx] == '{':
            depth += 1; idx += 1
        elif text[idx] == '}':
            depth -= 1; idx += 1
        else:
            idx += 1
    return text[begin:idx - 1]

def audit_vcl(text: str):
    clean = strip_comments_vcl(text)
    findings = []

    # Concatenate multiple sub definitions of the same name (VCL semantics)
    subs = {}
    for name, body in extract_blocks(clean, "sub"):
        subs[name] = subs.get(name, "") + "\n" + body
    recv = subs.get("vcl_recv", "")

    # VAR-001: PURGE/BAN handler (== or ~) must guard with client.ip ~ inside that branch
    purge_pat = re.compile(r'if\s*\([^)]*req\.method\s*(?:==|~)\s*"[^"]*(?:PURGE|BAN)[^"]*"[^)]*\)', re.I)
    for m in purge_pat.finditer(recv):
        cond = m.group(0)
        body = extract_if_body(recv, m.end())
        if not (re.search(r"client\.ip\s*~", cond) or re.search(r"client\.ip\s*~", body)):
            findings.append({"rule": "VAR-001", "severity": "HIGH", "msg": "vcl_recv 允许 PURGE/BAN 请求但该分支未使用 ACL (client.ip ~ ...) 限制来源 IP。"})
            break

    # VAR-002: Per-header check for cache-poisoning headers
    poison_headers = ("X-Forwarded-Host", "X-Host", "X-Original-URL", "X-Rewrite-URL")
    for hdr in poison_headers:
        if re.search(rf"req\.http\.{hdr}\b", recv, re.I):
            if not re.search(rf"unset\s+req\.http\.{hdr}\b", recv, re.I):
                findings.append({"rule": "VAR-002", "severity": "HIGH", "msg": f"vcl_recv 引用 {hdr} 未清理，存在 Web 缓存投毒风险。"})
                break

    # VAR-003: Overly permissive ACL via ipaddress (0.0.0.0/0, ::/0, ::0/0, /1 split)
    for acl_name, body in extract_blocks(clean, "acl"):
        for m in re.finditer(r'"([^"]+)"\s*(?:/\s*(\d+))?', body):
            ip_str, prefix = m.group(1), m.group(2)
            try:
                net_str = f"{ip_str}/{prefix}" if prefix is not None else ip_str
                net = ipaddress.ip_network(net_str, strict=False)
                if net.prefixlen <= 1:
                    findings.append({"rule": "VAR-003", "severity": "CRITICAL", "msg": f"ACL '{acl_name}' 包含过宽网段 {net}。"})
                    break
            except ValueError:
                continue

    # VAR-004: Caching authenticated responses — require Authorization branch with return(pass)
    if recv:
        auth_ok = False
        for m in re.finditer(r"if\s*\([^)]*req\.http\.Authorization[^)]*\)", recv, re.I):
            if re.search(r"return\s*\(\s*pass\s*\)", extract_if_body(recv, m.end()), re.I):
                auth_ok = True
                break
        if not auth_ok:
            findings.append({"rule": "VAR-004", "severity": "MEDIUM", "msg": "vcl_recv 未对带 Authorization 头的请求执行 return (pass)，可能缓存私有响应。"})

    # VAR-005: Fingerprint headers in vcl_deliver
    deliver = subs.get("vcl_deliver", "")
    if deliver and not re.search(r"unset\s+resp\.http\.(?:X-Varnish|Via|Server)", deliver, re.I):
        findings.append({"rule": "VAR-005", "severity": "LOW", "msg": "vcl_deliver 未清理 X-Varnish/Via/Server 指纹头。"})

    # VAR-006: Backend pointing to wildcard 0.0.0.0 or ::
    for bname, body in extract_blocks(clean, "backend"):
        if re.search(r'\.host\s*=\s*"(?:0\.0\.0\.0|::)"', body):
            findings.append({"rule": "VAR-006", "severity": "HIGH", "msg": f"backend '{bname}' 配置了通配主机 0.0.0.0 或 ::。"})

    return findings

BAD_SAMPLE = """
vcl 4.1;
acl purge_acl { "::0"/0; }
backend default { .host = "0.0.0.0"; .port = "8080"; }
sub vcl_recv {
    set req.http.X-Brace = "}";
    if (client.ip ~ other_acl) { set req.http.X-Other = "1"; }
    if (req.method ~ "PURGE|BAN") { return (purge); }
    unset req.http.X-Original-URL;
    set req.http.Host = req.http.X-Forwarded-Host;
    unset req.http.Authorization;
}
sub vcl_deliver {
    set resp.http.X-Cache = "HIT";
}
"""

GOOD_SAMPLE = """
vcl 4.1;
acl purge_acl { "127.0.0.1"; "10.0.0.0"/8; }
backend default { .host = "127.0.0.1"; .port = "8080"; }
sub vcl_recv {
    unset req.http.X-Forwarded-Host;
    if (req.method == "PURGE") {
        if (!client.ip ~ purge_acl) { return (synth(405)); }
        return (purge);
    }
    if (req.http.Authorization) { return (pass); }
}
sub vcl_deliver {
    unset resp.http.X-Varnish;
    unset resp.http.Via;
    unset resp.http.Server;
}
"""

def main():
    ap = argparse.ArgumentParser(description="Offline Varnish VCL Security Auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        bad_res = audit_vcl(BAD_SAMPLE)
        good_res = audit_vcl(GOOD_SAMPLE)
        assert len(bad_res) == 6, f"Expected 6 bad findings, got {len(bad_res)}: {bad_res}"
        assert len(good_res) == 0, f"Expected 0 good findings, got {good_res}"
        print(json.dumps({"self_test": "PASS", "bad": len(bad_res), "good": len(good_res)}))
        return
    if not args.file:
        ap.error("Provide a VCL file path or --self-test")
    with open(args.file, "r", encoding="utf-8") as f:
        res = audit_vcl(f.read())
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else "\n".join(f"[{r['severity']}] {r['rule']}: {r['msg']}" for r in res) or "PASS: 0 issues found.")

if __name__ == "__main__":
    main()
