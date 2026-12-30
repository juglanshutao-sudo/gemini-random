#!/usr/bin/env python3
"""NATS Server configuration (nats-server.conf) auth, TLS & JetStream security auditor (V2 brace-aware)."""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple


SEV_ORDER = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SARIF_LEVEL = {"LOW": "note", "MEDIUM": "warning", "HIGH": "error", "CRITICAL": "error"}


def _strip_inline_comment(line: str, markers=("#",)) -> str:
    in_q = None
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if in_q:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == in_q:
                in_q = None
        else:
            if ch in ("'", '"'):
                in_q = ch
            else:
                for m in markers:
                    if line.startswith(m, i):
                        return line[:i].strip()
        i += 1
    return line.strip()


def to_sarif(tool_name: str, findings: list, filepath: str) -> dict:
    rules = {}
    results = []
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules:
            rules[rid] = {
                "id": rid,
                "shortDescription": {"text": f["message"]},
                "properties": {"severity": f["severity"]},
            }
        results.append({
            "ruleId": rid,
            "level": SARIF_LEVEL.get(f["severity"], "warning"),
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": filepath},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(rules.values())}},
            "results": results,
        }],
    }


def run_cli(tool_name: str, audit_fn, argv=None) -> int:
    parser = argparse.ArgumentParser(description=f"{tool_name} security configuration auditor")
    parser.add_argument("config_file", help="Path to configuration file to audit")
    parser.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    parser.add_argument("--fail-on", choices=["LOW", "MEDIUM", "HIGH", "CRITICAL"], default=None)
    args = parser.parse_args(argv)
    p = Path(args.config_file)
    if not p.is_file():
        print(f"Error: file not found: {args.config_file}", file=sys.stderr)
        return 2
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
        findings = audit_fn(text)
    except Exception as exc:
        print(f"Error parsing {args.config_file}: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps({"file": str(p), "findings": findings}, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(tool_name, findings, str(p)), indent=2))
    else:
        if not findings:
            print(f"[OK] {p}: no security issues detected.")
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")

    if args.fail_on:
        thresh = SEV_ORDER[args.fail_on]
        if any(SEV_ORDER.get(f["severity"], 0) >= thresh for f in findings):
            return 1
    return 0



def _extract_top_blocks(lines: List[Tuple[int, str]]) -> Tuple[List[Tuple[int, str]], Dict[str, Tuple[int, str]]]:
    """Separate top-level scalar lines from brace-balanced top-level blocks."""
    top_scalars = []
    blocks: Dict[str, Tuple[int, str]] = {}
    cur_name = None
    cur_start = 1
    cur_buf = []
    depth = 0

    for ln, s in lines:
        if cur_name is None:
            m = re.match(r"^([a-zA-Z_][a-zA-Z0-9_]*)\s*[:=]?\s*\{(.*)$", s)
            if m:
                cur_name = m.group(1).lower()
                cur_start = ln
                rest = m.group(2)
                depth = 1 + rest.count("{") - rest.count("}")
                cur_buf = [rest]
                if depth <= 0:
                    blocks[cur_name] = (cur_start, "\n".join(cur_buf))
                    cur_name = None
                continue
            top_scalars.append((ln, s))
        else:
            depth += s.count("{") - s.count("}")
            cur_buf.append(s)
            if depth <= 0:
                blocks[cur_name] = (cur_start, "\n".join(cur_buf))
                cur_name = None
    if cur_name is not None:
        blocks[cur_name] = (cur_start, "\n".join(cur_buf))
    return top_scalars, blocks


def audit_nats_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    lines = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        cleaned = _strip_inline_comment(raw, markers=("#", "//"))
        if cleaned:
            lines.append((lineno, cleaned))

    top_scalars, blocks = _extract_top_blocks(lines)

    # 1. Authentication presence (require non-empty auth/accounts/operator)
    has_auth = False
    for k in ("authorization", "accounts"):
        if k in blocks and re.search(r"\b(users|user|token|nkey|nkeys|jwt)\b", blocks[k][1]):
            has_auth = True
    if any(re.match(r"^(operator|resolver)\s*[:=]", s) for _, s in top_scalars):
        has_auth = True
    if not has_auth:
        findings.append({"rule_id": "NATS-AUTH-001", "severity": "CRITICAL", "line": 1, "message": "No non-empty authorization, accounts, or operator configuration found; unauthenticated client access allowed."})

    # 2. Plaintext password/token (only exempt bcrypt $2a$/$2b$/$2y$ or explicit $ENV_VAR / ${ENV_VAR})
    for ln, line in lines:
        for m in re.finditer(r"\b(password|token)\s*[:=]\s*[\"']?([^\"'\s,\}]+)[\"']?", line):
            val = m.group(2)
            is_bcrypt = bool(re.match(r"^\$2[aby]\$\d{2}\$", val))
            is_env = bool(re.match(r"^\$\{?[A-Z_][A-Z0-9_]*\}?$", val)) or val.startswith("{{")
            if not is_bcrypt and not is_env:
                findings.append({"rule_id": "NATS-AUTH-002", "severity": "HIGH", "line": ln, "message": "Plaintext password/token detected; use bcrypt ($2a$/$2b$) hashes, NKey/JWT, or $ENV_VAR."})
        if re.search(r"\bno_auth_user\s*[:=]", line):
            findings.append({"rule_id": "NATS-AUTH-003", "severity": "HIGH", "line": ln, "message": "no_auth_user allows anonymous client connections without credentials."})

    # 3. Top-level client TLS (not masked by nested cluster/leafnodes TLS!)
    if "tls" not in blocks:
        findings.append({"rule_id": "NATS-TLS-001", "severity": "HIGH", "line": 1, "message": "No top-level client TLS block configured; client traffic is unencrypted."})
    for sub in ("cluster", "leafnodes", "websocket", "gateway"):
        if sub in blocks and not re.search(r"\btls\s*[:=]?\s*\{", blocks[sub][1]):
            findings.append({"rule_id": "NATS-TLS-005", "severity": "HIGH", "line": blocks[sub][0], "message": f"Sub-block '{sub}' lacks its own TLS configuration."})

    for ln, line in lines:
        if re.search(r"\binsecure\s*[:=]\s*true\b", line, re.IGNORECASE):
            findings.append({"rule_id": "NATS-TLS-002", "severity": "CRITICAL", "line": ln, "message": "TLS 'insecure: true' disables certificate verification."})
        if re.search(r"\bverify\s*[:=]\s*false\b", line, re.IGNORECASE):
            findings.append({"rule_id": "NATS-TLS-003", "severity": "MEDIUM", "line": ln, "message": "TLS client certificate verification ('verify: false') is disabled."})
        if re.search(r"\ballow_non_tls\s*[:=]\s*true\b", line, re.IGNORECASE):
            findings.append({"rule_id": "NATS-TLS-004", "severity": "HIGH", "line": ln, "message": "allow_non_tls: true permits plaintext downgrade alongside TLS."})

    # 4. Monitoring http_port / http (ignore -1 and distinguish loopback vs exposed)
    for ln, line in top_scalars:
        m_port = re.match(r"^http_port\s*[:=]\s*(-?\d+)", line)
        if m_port and int(m_port.group(1)) > 0:
            findings.append({"rule_id": "NATS-MON-001", "severity": "MEDIUM", "line": ln, "message": "Plaintext HTTP monitoring endpoint (http_port) enabled; prefer https_port bound to localhost."})
        m_http = re.match(r"^http\s*[:=]\s*[\"']?([^\"'\s]+)[\"']?", line)
        if m_http:
            addr = m_http.group(1)
            if not addr.startswith(("127.0.0.1:", "localhost:", "[::1]:")):
                findings.append({"rule_id": "NATS-MON-001", "severity": "MEDIUM", "line": ln, "message": f"Plaintext HTTP monitoring '{addr}' exposed beyond loopback; use https_port or bind to 127.0.0.1."})
        if re.match(r"^(debug|trace|trace_verbose)\s*[:=]\s*true\b", line, re.IGNORECASE):
            findings.append({"rule_id": "NATS-LOG-001", "severity": "LOW", "line": ln, "message": "Verbose debug/trace logging enabled; may leak sensitive subjects or payloads in production."})

    # 5. JetStream (brace-balanced block extraction)
    js_on = "jetstream" in blocks or any(re.match(r"^jetstream\s*[:=]\s*(enabled|true)\b", s, re.IGNORECASE) for _, s in top_scalars)
    if js_on:
        js_ln = blocks["jetstream"][0] if "jetstream" in blocks else next(ln for ln, s in top_scalars if s.lower().startswith("jetstream"))
        js_body = blocks["jetstream"][1] if "jetstream" in blocks else ""
        if not re.search(r"\b(cipher|key)\s*[:=]", js_body):
            findings.append({"rule_id": "NATS-JS-001", "severity": "MEDIUM", "line": js_ln, "message": "JetStream enabled without at-rest encryption ('cipher' / 'key' or NATS_JETSTREAM_KEY)."})
        if not re.search(r"\bmax_mem(ory_store)?\s*[:=]", js_body) and not re.search(r"\bmax_file(_store)?\s*[:=]", js_body):
            findings.append({"rule_id": "NATS-JS-002", "severity": "LOW", "line": js_ln, "message": "JetStream lacks explicit max_mem/max_file quotas, risking disk/RAM exhaustion."})

    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("nats-server-auditor", audit_nats_conf))
