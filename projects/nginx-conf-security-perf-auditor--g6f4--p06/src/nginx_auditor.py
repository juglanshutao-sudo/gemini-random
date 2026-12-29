"""Offline nginx.conf security & hardening static auditor CLI (V2 AST tokenizer)."""

from __future__ import annotations
import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str


@dataclass
class BlockNode:
    btype: str
    args: list[str]
    line: int
    directives: list[tuple[int, str, list[str]]] = field(default_factory=list)
    children: list["BlockNode"] = field(default_factory=list)


def _tokenize_nginx(text: str) -> list[tuple[str, int]]:
    tokens: list[tuple[str, int]] = []
    i, n, line = 0, len(text), 1
    while i < n:
        ch = text[i]
        if ch == "\n":
            line += 1
            i += 1
        elif ch.isspace():
            i += 1
        elif ch == "#":
            while i < n and text[i] != "\n":
                i += 1
        elif ch in ("{", "}", ";"):
            tokens.append((ch, line))
            i += 1
        elif ch in ("'", '"'):
            q = ch
            start_line = line
            i += 1
            buf = []
            while i < n:
                c = text[i]
                if c == "\\" and i + 1 < n:
                    buf.append(text[i + 1])
                    i += 2
                    continue
                if c == q:
                    i += 1
                    break
                if c == "\n":
                    line += 1
                buf.append(c)
                i += 1
            tokens.append(("".join(buf), start_line))
        else:
            start_line = line
            buf = []
            while i < n and not text[i].isspace() and text[i] not in ("{", "}", ";", "#"):
                buf.append(text[i])
                i += 1
            tokens.append(("".join(buf), start_line))
    return tokens


def _parse_ast(text: str) -> BlockNode:
    tokens = _tokenize_nginx(text)
    root = BlockNode("root", [], 1)
    stack = [root]
    cur: list[tuple[str, int]] = []
    for tok, lineno in tokens:
        if tok == "{":
            if cur:
                btype = cur[0][0].lower()
                bargs = [t for t, _ in cur[1:]]
                node = BlockNode(btype, bargs, cur[0][1])
                stack[-1].children.append(node)
                stack.append(node)
                cur = []
        elif tok == "}":
            if cur:
                stack[-1].directives.append((cur[0][1], cur[0][0].lower(), [t for t, _ in cur[1:]]))
                cur = []
            if len(stack) > 1:
                stack.pop()
        elif tok == ";":
            if cur:
                stack[-1].directives.append((cur[0][1], cur[0][0].lower(), [t for t, _ in cur[1:]]))
                cur = []
        else:
            cur.append((tok, lineno))
    return root


def audit_nginx_conf(text: str) -> list[Finding]:
    root = _parse_ast(text)
    findings: list[Finding] = []
    has_limit_req = False

    def walk(node: BlockNode, inherited_headers: set[str], inherited_tokens_off: bool) -> None:
        nonlocal has_limit_req
        own_headers: set[str] = set()
        tokens_off = inherited_tokens_off
        explicit_tokens = False

        for lineno, d, args in node.directives:
            if d == "server_tokens":
                explicit_tokens = True
                if args and args[0].lower() == "off":
                    tokens_off = True
                else:
                    tokens_off = False
                    findings.append(Finding("NGX001", "MEDIUM", lineno, "server_tokens is enabled; set 'server_tokens off;'."))
            elif d == "ssl_protocols":
                weak = [p for p in args if p.upper() in ("SSLV2", "SSLV3", "TLSV1", "TLSV1.1")]
                if weak:
                    findings.append(Finding("NGX002", "HIGH", lineno, f"Weak TLS/SSL protocols enabled: {', '.join(weak)}."))
            elif d == "add_header" and args:
                own_headers.add(args[0].lower())
            elif d == "alias" and args and node.btype == "location":
                loc_path = node.args[-1] if node.args else ""
                alias_path = args[0]
                if not loc_path.endswith("/") and alias_path.endswith("/"):
                    findings.append(Finding("NGX004", "HIGH", lineno, f"Alias path traversal risk: location '{loc_path}' lacks trailing '/' while alias '{alias_path}' ends with '/'."))
            elif d == "autoindex" and args and args[0].lower() == "on":
                findings.append(Finding("NGX005", "MEDIUM", lineno, "autoindex on exposes directory listings."))
            elif d == "proxy_pass" and args:
                target = args[0]
                if target.startswith("$") or re.search(r"https?://[^/]*\$", target):
                    findings.append(Finding("NGX006", "HIGH", lineno, f"Dynamic variable host in proxy_pass ('{target}') risks SSRF."))
            elif d in ("limit_req_zone", "limit_req"):
                has_limit_req = True

        if node.btype in ("server", "location", "if") and own_headers and inherited_headers:
            dropped = inherited_headers - own_headers
            if dropped:
                findings.append(
                    Finding(
                        "NGX003",
                        "HIGH",
                        node.line,
                        f"add_header inheritance trap in {node.btype} '{' '.join(node.args)}': drops parent headers {sorted(dropped)}.",
                    )
                )

        if node.btype == "server" and not tokens_off and not explicit_tokens:
            findings.append(Finding("NGX001", "MEDIUM", node.line, "Server block inherits default 'server_tokens on'; set 'server_tokens off;'."))

        effective_headers = own_headers if own_headers else inherited_headers
        for ch in node.children:
            walk(ch, effective_headers, tokens_off)

    walk(root, set(), False)
    if not has_limit_req:
        findings.append(Finding("NGX007", "LOW", 1, "No rate-limiting directive (limit_req_zone / limit_req) configured."))
    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit nginx.conf for security and hardening hazards.")
    ap.add_argument("config_path", help="Path to nginx.conf")
    ap.add_argument("--json", action="store_true", dest="as_json")
    args = ap.parse_args(argv)
    findings = audit_nginx_conf(Path(args.config_path).read_text(encoding="utf-8"))
    if args.as_json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} L{f.line}: {f.message}")
    return 1 if any(f.severity == "HIGH" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
