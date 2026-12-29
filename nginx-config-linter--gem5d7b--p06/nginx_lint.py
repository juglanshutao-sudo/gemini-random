#!/usr/bin/env python3
"""Offline Nginx Configuration Security & Best-Practice Linter CLI (V3 hardened)."""
import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple


def tokenize_nginx(text: str) -> List[Tuple[int, str]]:
    """Return list of (line_no, token) stripping comments (only after whitespace/BOL) and preserving quoted strings."""
    tokens: List[Tuple[int, str]] = []
    i, n = 0, len(text)
    line = 1
    while i < n:
        ch = text[i]
        if ch == "\n":
            line += 1
            i += 1
        elif ch.isspace():
            i += 1
        elif ch == "#" and (i == 0 or text[i - 1].isspace()):
            while i < n and text[i] != "\n":
                i += 1
        elif ch in ("{", "}", ";"):
            tokens.append((line, ch))
            i += 1
        elif ch in ('"', "'"):
            quote = ch
            start_line = line
            i += 1
            buf = []
            while i < n and text[i] != quote:
                if text[i] == "\\" and i + 1 < n:
                    buf.append(text[i + 1])
                    i += 2
                else:
                    if text[i] == "\n":
                        line += 1
                    buf.append(text[i])
                    i += 1
            i += 1
            tokens.append((start_line, "".join(buf)))
        else:
            start_line = line
            buf = []
            while i < n and not text[i].isspace() and text[i] not in ("{", "}", ";"):
                buf.append(text[i])
                i += 1
            tokens.append((start_line, "".join(buf)))
    return tokens


def parse_blocks(tokens: List[Tuple[int, str]], pos: int = 0) -> Tuple[List[Dict], int]:
    nodes = []
    cur: List[str] = []
    cur_line = 0
    while pos < len(tokens):
        line, tok = tokens[pos]
        if tok == "}":
            return nodes, pos + 1
        elif tok == ";":
            if cur:
                nodes.append({"type": "directive", "name": cur[0], "args": cur[1:], "line": cur_line})
                cur = []
            pos += 1
        elif tok == "{":
            name = cur[0] if cur else ""
            args = cur[1:] if cur else []
            cur = []
            children, pos = parse_blocks(tokens, pos + 1)
            nodes.append({"type": "block", "name": name, "args": args, "line": cur_line, "children": children})
        else:
            if not cur:
                cur_line = line
            cur.append(tok)
            pos += 1
    return nodes, pos


def audit_nginx(text: str) -> List[Dict]:
    tokens = tokenize_nginx(text)
    ast, _ = parse_blocks(tokens, 0)
    findings: List[Dict] = []

    def walk(nodes: List[Dict], parent_add_headers: List[str], tokens_off_inherited: bool = False):
        local_headers = [n["args"][0].lower() for n in nodes if n["type"] == "directive" and n["name"] == "add_header" and n["args"]]
        effective_headers = local_headers if local_headers else parent_add_headers
        has_server_tokens_off = tokens_off_inherited or any(
            n["type"] == "directive" and n["name"] == "server_tokens" and n["args"] and n["args"][0].lower() == "off"
            for n in nodes
        )

        for n in nodes:
            if n["type"] == "directive":
                name = n["name"]
                args = n["args"]
                if name == "server_tokens" and args and args[0].lower() == "on":
                    findings.append({"rule": "NGX001", "severity": "MEDIUM", "line": n["line"], "message": "server_tokens on leaks Nginx version in response headers."})
                elif name == "autoindex" and args and args[0].lower() == "on":
                    findings.append({"rule": "NGX002", "severity": "HIGH", "line": n["line"], "message": "autoindex on exposes directory listings."})
                elif name == "ssl_protocols":
                    weak = [p for p in args if p in {"SSLv2", "SSLv3", "TLSv1", "TLSv1.1"}]
                    if weak:
                        findings.append({"rule": "NGX003", "severity": "HIGH", "line": n["line"], "message": f"Deprecated TLS/SSL protocol(s) enabled: {', '.join(weak)}."})
            elif n["type"] == "block":
                bname = n["name"]
                bargs = n["args"]
                if bname == "server":
                    srv_headers = [c["args"][0].lower() for c in n["children"] if c["type"] == "directive" and c["name"] == "add_header" and c["args"]]
                    eff_srv_headers = srv_headers if srv_headers else effective_headers
                    srv_tokens_off = has_server_tokens_off or any(
                        c["type"] == "directive" and c["name"] == "server_tokens" and c["args"] and c["args"][0].lower() == "off"
                        for c in n["children"]
                    )
                    if not srv_tokens_off:
                        findings.append({"rule": "NGX001", "severity": "LOW", "line": n["line"], "message": "server_tokens off not set in server/http context."})
                    is_ssl = any(
                        c["type"] == "directive" and c["name"] == "listen" and any(a.lower() == "ssl" for a in c["args"])
                        for c in n["children"]
                    )
                    if is_ssl and "strict-transport-security" not in eff_srv_headers:
                        findings.append({"rule": "NGX004", "severity": "MEDIUM", "line": n["line"], "message": "HTTPS server block missing Strict-Transport-Security (HSTS) header."})
                    walk(n["children"], eff_srv_headers, srv_tokens_off)
                elif bname in ("location", "if"):
                    loc_label = " ".join(bargs)
                    is_regex = bname == "location" and len(bargs) >= 2 and bargs[0] in ("~", "~*")
                    loc_path = bargs[-1] if bargs else ""
                    if bname == "location" and not is_regex:
                        for c in n["children"]:
                            if c["type"] == "directive" and c["name"] == "alias" and c["args"]:
                                alias_target = c["args"][0]
                                if not loc_path.endswith("/") and alias_target.endswith("/"):
                                    findings.append({
                                        "rule": "NGX005",
                                        "severity": "CRITICAL",
                                        "line": c["line"],
                                        "message": f"Alias path traversal risk: location '{loc_path}' lacks trailing '/' while alias '{alias_target}' ends with '/'."
                                    })
                                elif loc_path.endswith("/") and not alias_target.endswith("/"):
                                    findings.append({
                                        "rule": "NGX005",
                                        "severity": "MEDIUM",
                                        "line": c["line"],
                                        "message": f"Alias trailing-slash mismatch: location '{loc_path}' ends with '/' while alias '{alias_target}' does not."
                                    })
                    blk_headers = [c["args"][0].lower() for c in n["children"] if c["type"] == "directive" and c["name"] == "add_header" and c["args"]]
                    if effective_headers and blk_headers:
                        dropped = [h for h in effective_headers if h not in blk_headers]
                        if dropped:
                            findings.append({
                                "rule": "NGX006",
                                "severity": "HIGH",
                                "line": n["line"],
                                "message": f"add_header inheritance trap in {bname} '{loc_label}': defining add_header drops parent header(s): {', '.join(dropped)}."
                            })
                    walk(n["children"], blk_headers if blk_headers else effective_headers, has_server_tokens_off)
                else:
                    walk(n["children"], effective_headers, has_server_tokens_off)

    walk(ast, [], False)
    return findings


def run_self_tests() -> int:
    bad_conf = """
http {
    add_header X-Content-Type-Options "nosniff";
    server {
        listen 443 SSL;
        ssl_protocols TLSv1 TLSv1.2;
        location /static {
            alias /var/www/static/;
            autoindex on;
            add_header Cache-Control "public, max-age=3600";
            if ($request_method = OPTIONS) {
                add_header Access-Control-Allow-Origin "*";
            }
        }
    }
}
"""
    f1 = audit_nginx(bad_conf)
    rules1 = [f["rule"] for f in f1]
    assert {"NGX001", "NGX002", "NGX003", "NGX004", "NGX005", "NGX006"}.issubset(set(rules1)), f"Missing rules: {rules1}"
    assert rules1.count("NGX006") == 2, f"Expected 2 NGX006 traps (location + if), got {f1}"

    # V3 regression: HSTS in http inherited by SSL server + URL with #frag not truncated
    good_conf = """
http {
    server_tokens off;
    add_header Strict-Transport-Security "max-age=63072000" always;
    server {
        listen 443 ssl http2;
        ssl_protocols TLSv1.2 TLSv1.3;
        location /go {
            return 301 https://example.com/#frag;
        }
        location /static/ {
            alias /var/www/static/;
        }
    }
}
"""
    f2 = audit_nginx(good_conf)
    assert len(f2) == 0, f"Expected 0 findings, got {f2}"
    print("nginx_lint self-test: 3/3 PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline Nginx config security & best-practice linter.")
    ap.add_argument("files", nargs="*")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    out = []
    for f in args.files:
        for item in audit_nginx(Path(f).read_text(encoding="utf-8")):
            item["file"] = f
            out.append(item)
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        for item in out:
            print(f"[{item['severity']}] {item['rule']} L{item['line']}: {item['message']}")
    return 1 if any(x["severity"] in {"CRITICAL", "HIGH"} for x in out) else 0


if __name__ == "__main__":
    sys.exit(main())
