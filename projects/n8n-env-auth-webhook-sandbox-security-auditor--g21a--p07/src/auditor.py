#!/usr/bin/env python3
"""Offline defensive n8n .env / config.json security auditor (V2)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
DANGEROUS_MODULES = {"*", "child_process", "fs", "net", "vm", "os", "http", "https"}


def _strip_inline_comment(val: str) -> str:
    quote = None
    buf = []
    for ch in val:
        if ch in ("'", '"') and quote is None:
            quote = ch
            continue
        if ch == quote:
            quote = None
            continue
        if ch == "#" and quote is None:
            break
        buf.append(ch)
    return "".join(buf).strip()


def _flatten_json(obj: dict, prefix: str = "") -> dict[str, str]:
    out: dict[str, str] = {}
    for k, v in obj.items():
        key = f"{prefix}_{k}" if prefix else k
        if isinstance(v, dict):
            out.update(_flatten_json(v, key))
        else:
            out[key.upper()] = str(v)
    return out


def _parse_config(text: str) -> dict[str, tuple[str, int]]:
    s = text.strip()
    if s.startswith("{"):
        data = json.loads(s)
        flat = _flatten_json(data)
        return {k: (v.strip(), 1) for k, v in flat.items()}
    env: dict[str, tuple[str, int]] = {}
    for idx, line in enumerate(text.splitlines(), start=1):
        ls = line.strip()
        if not ls or ls.startswith("#") or "=" not in ls:
            continue
        k, v = ls.split("=", 1)
        env[k.strip().upper()] = (_strip_inline_comment(v), idx)
    return env


def _is_falsy(val: str) -> bool:
    return val.strip().lower() in ("false", "0", "no", "off")


def audit_n8n_config(text: str) -> list[dict]:
    env = _parse_config(text)
    findings: list[dict] = []

    def get(k: str) -> tuple[str, int]:
        return env.get(k, ("", 1))

    proto, ln = get("N8N_PROTOCOL")
    if proto.lower() == "http":
        findings.append({"id": "N8N-TLS-001", "severity": "HIGH", "line": ln, "message": "N8N_PROTOCOL is plaintext http."})
    wh, ln = get("WEBHOOK_URL")
    if wh.lower().startswith("http://"):
        findings.append({"id": "N8N-TLS-002", "severity": "HIGH", "line": ln, "message": "WEBHOOK_URL uses plaintext http://."})
    sc, ln = get("N8N_SECURE_COOKIE")
    if sc and _is_falsy(sc):
        findings.append({"id": "N8N-COOKIE-001", "severity": "HIGH", "line": ln, "message": f"N8N_SECURE_COOKIE is disabled ({sc})."})

    for var in ("NODE_FUNCTION_ALLOW_EXTERNAL", "NODE_FUNCTION_ALLOW_BUILTIN"):
        val, ln = get(var)
        toks = {t.strip().lower() for t in val.split(",") if t.strip()}
        hit = sorted(toks & DANGEROUS_MODULES)
        if hit:
            findings.append({"id": "N8N-SANDBOX-001", "severity": "CRITICAL", "line": ln, "message": f"{var} permits risky module(s): {', '.join(hit)}."})

    bea, ln = get("N8N_BLOCK_ENV_ACCESS_IN_NODE")
    if bea and _is_falsy(bea):
        findings.append({"id": "N8N-ENV-001", "severity": "HIGH", "line": ln, "message": "N8N_BLOCK_ENV_ACCESS_IN_NODE is disabled."})

    ek_key = "N8N_ENCRYPTION_KEY" if "N8N_ENCRYPTION_KEY" in env else ("ENCRYPTIONKEY" if "ENCRYPTIONKEY" in env else None)
    if ek_key is None:
        findings.append({"id": "N8N-CRYPTO-001", "severity": "MEDIUM", "line": 1, "message": "N8N_ENCRYPTION_KEY is not explicitly configured."})
    else:
        ek, ln = env[ek_key]
        if len(ek) < 16:
            findings.append({"id": "N8N-CRYPTO-001", "severity": "CRITICAL", "line": ln, "message": "N8N_ENCRYPTION_KEY is shorter than 16 characters."})

    host, ln = get("N8N_HOST")
    if host in ("0.0.0.0", "::"):
        findings.append({"id": "N8N-NET-001", "severity": "MEDIUM", "line": ln, "message": f"N8N_HOST binds to wildcard address {host}."})
    return findings


def main() -> None:
    ap = argparse.ArgumentParser(description="Offline n8n .env/config.json security auditor")
    ap.add_argument("config", help="Path to .env or config.json")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    ap.add_argument("--fail-on", choices=("LOW", "MEDIUM", "HIGH", "CRITICAL"), default=None)
    args = ap.parse_args()
    try:
        text = Path(args.config).read_text(encoding="utf-8")
        findings = audit_n8n_config(text)
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        sys.exit(2)
    if args.format == "json":
        print(json.dumps({"findings": findings}, indent=2))
    elif args.format == "sarif":
        sarif = {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "n8n-env-auditor"}}, "results": [
            {"ruleId": f["id"], "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
             "message": {"text": f["message"]}} for f in findings]}]}
        print(json.dumps(sarif, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']} (line {f['line']}): {f['message']}")
    if args.fail_on and any(RANK[f["severity"]] >= RANK[args.fail_on] for f in findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
