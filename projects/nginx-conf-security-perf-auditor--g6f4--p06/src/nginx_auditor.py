"""Offline nginx.conf security & hardening static auditor CLI."""

from __future__ import annotations
import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str


def _strip_comments(line: str) -> str:
    out = []
    in_quote = None
    for ch in line:
        if ch in ("'", '"'):
            if in_quote is None:
                in_quote = ch
            elif in_quote == ch:
                in_quote = None
        if ch == "#" and in_quote is None:
            break
        out.append(ch)
    return "".join(out)


def audit_nginx_conf(text: str) -> list[Finding]:
    findings: list[Finding] = []
    lines = text.splitlines()
    block_stack: list[dict] = [{"type": "root", "arg": "", "headers": set(), "line": 0}]
    server_tokens_off = False
    has_limit_req = False

    for lineno, raw in enumerate(lines, 1):
        line = _strip_comments(raw).strip()
        if not line:
            continue
        if line.endswith("{"):
            header = line[:-1].strip()
            parts = header.split(None, 1)
            btype = parts[0] if parts else ""
            barg = parts[1].strip() if len(parts) > 1 else ""
            block_stack.append({"type": btype, "arg": barg, "headers": set(), "line": lineno})
            continue
        if line == "}":
            closed = block_stack.pop() if len(block_stack) > 1 else None
            if closed and closed["type"] == "location" and closed["headers"]:
                # Check if parent server/http block defined security headers that are now silently dropped!
                parent_headers = set()
                for anc in block_stack:
                    parent_headers |= anc["headers"]
                dropped = parent_headers - closed["headers"]
                if dropped:
                    findings.append(
                        Finding(
                            "NGX003",
                            "HIGH",
                            closed["line"],
                            f"add_header inheritance trap in location '{closed['arg']}': drops parent headers {sorted(dropped)}.",
                        )
                    )
            continue

        stmt = line.rstrip(";").strip()
        tokens = stmt.split()
        if not tokens:
            continue
        directive = tokens[0].lower()
        args = tokens[1:]
        cur = block_stack[-1]

        if directive == "server_tokens":
            if args and args[0].lower() == "off":
                server_tokens_off = True
            else:
                findings.append(Finding("NGX001", "MEDIUM", lineno, "server_tokens is enabled; set 'server_tokens off;' to hide NGINX version."))
        elif directive == "ssl_protocols":
            weak = [p for p in args if p.upper() in ("SSLV2", "SSLV3", "TLSV1", "TLSV1.1")]
            if weak:
                findings.append(Finding("NGX002", "HIGH", lineno, f"Weak TLS/SSL protocols enabled: {', '.join(weak)}."))
        elif directive == "add_header" and args:
            cur["headers"].add(args[0].strip('"\'').lower())
        elif directive == "alias" and args and cur["type"] == "location":
            loc_path = cur["arg"].split()[-1] if cur["arg"] else ""
            alias_path = args[0]
            if not loc_path.endswith("/") and alias_path.endswith("/"):
                findings.append(
                    Finding(
                        "NGX004",
                        "HIGH",
                        lineno,
                        f"Alias path traversal risk: location '{loc_path}' lacks trailing '/' while alias '{alias_path}' ends with '/'.",
                    )
                )
        elif directive == "autoindex" and args and args[0].lower() == "on":
            findings.append(Finding("NGX005", "MEDIUM", lineno, "autoindex on exposes directory listings."))
        elif directive == "proxy_pass" and args:
            target = args[0]
            if "$" in target and re.match(r"https?://\$", target):
                findings.append(Finding("NGX006", "HIGH", lineno, f"Dynamic variable host in proxy_pass ('{target}') risks SSRF."))
        elif directive in ("limit_req_zone", "limit_req"):
            has_limit_req = True

    if not server_tokens_off and not any(f.rule_id == "NGX001" for f in findings):
        findings.append(Finding("NGX001", "MEDIUM", 1, "Missing 'server_tokens off;' (NGINX exposes version by default)."))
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
