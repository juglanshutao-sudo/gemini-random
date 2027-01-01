#!/usr/bin/env python3
"""Offline CryptPad config.js / JSON E2EE & Sandbox Security Auditor (V3)."""
import ast
import json
import operator
import re
import sys
from urllib.parse import urlparse

_SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.FloorDiv: operator.floordiv,
    ast.Pow: operator.pow,
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _safe_eval_int(expr: str):
    """Safely evaluate integer arithmetic expressions such as `500 * 1024 * 1024`."""
    try:
        node = ast.parse(expr, mode="eval").body
    except SyntaxError:
        return None

    def _eval(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, int) and not isinstance(n.value, bool):
            return n.value
        if isinstance(n, ast.UnaryOp) and type(n.op) in _SAFE_OPS:
            return _SAFE_OPS[type(n.op)](_eval(n.operand))
        if isinstance(n, ast.BinOp) and type(n.op) in _SAFE_OPS:
            left, right = _eval(n.left), _eval(n.right)
            if isinstance(n.op, ast.Pow) and right > 64:
                raise ValueError("exponent too large")
            return _SAFE_OPS[type(n.op)](left, right)
        raise ValueError("unsupported AST node")

    try:
        return int(_eval(node))
    except Exception:
        return None


def _strip_js_comments(text: str) -> str:
    """Strip // and /* */ comments while preserving string literals."""
    out = []
    i, n = 0, len(text)
    in_str = None
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == in_str:
                in_str = None
            i += 1
        else:
            if ch in ("'", '"'):
                in_str = ch
                out.append(ch)
                i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "/":
                while i < n and text[i] != "\n":
                    i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "*":
                i += 2
                while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                    i += 1
                i += 2
            else:
                out.append(ch)
                i += 1
    return "".join(out)


def parse_cryptpad_config(text: str) -> dict:
    """Support both JSON and JS `module.exports = { ... };` with comments & multiline arrays."""
    stripped = text.strip()
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        pass
    cleaned = _strip_js_comments(stripped)
    out = {}
    # 1. Extract multi-line array values first (e.g., adminKeys: [\n  '...',\n])
    for m in re.finditer(r'([A-Za-z_][A-Za-z0-9_]*)\s*:\s*\[([^\]]*)\]', cleaned, flags=re.S):
        k, body = m.group(1), m.group(2).strip()
        if not body:
            out[k] = []
        else:
            items = [it.strip().strip("'\"") for it in body.split(",") if it.strip().strip("'\"")]
            out[k] = items
    # 2. Extract scalar key-value pairs (skip keys already parsed as arrays)
    for m in re.finditer(r'([A-Za-z_][A-Za-z0-9_]*)\s*:\s*([^,\n}\[]+)', cleaned):
        k, raw = m.group(1), m.group(2).strip().rstrip(";")
        if k in out:
            continue
        if raw in ("true", "false"):
            out[k] = (raw == "true")
        elif (raw.startswith("'") and raw.endswith("'")) or (raw.startswith('"') and raw.endswith('"')):
            out[k] = raw[1:-1]
        else:
            val = _safe_eval_int(raw)
            out[k] = val if val is not None else raw
    return out


def _origin_tuple(url: str):
    p = urlparse(url)
    if not p.scheme or not p.hostname:
        return None
    port = p.port or (443 if p.scheme == "https" else 80 if p.scheme == "http" else None)
    return (p.scheme.lower(), p.hostname.lower(), port)


def audit_config(cfg: dict) -> dict:
    findings = []

    def add(rule_id, severity, title, detail, fix):
        findings.append({"id": rule_id, "severity": severity, "title": title, "detail": detail, "remediation": fix})

    unsafe_origin = str(cfg.get("httpUnsafeOrigin", ""))
    safe_origin = str(cfg.get("httpSafeOrigin", ""))
    # CP-001: Missing or identical sandbox origin (full scheme+host+port comparison)
    if not safe_origin or (unsafe_origin and _origin_tuple(safe_origin) == _origin_tuple(unsafe_origin)):
        add("CP-001", "CRITICAL", "Missing or Same-Origin Sandbox Domain",
            f"httpSafeOrigin={safe_origin!r} must be a distinct origin from httpUnsafeOrigin={unsafe_origin!r} to isolate untrusted user documents.",
            "Configure a separate domain/subdomain for httpSafeOrigin with strict CSP headers.")
    # CP-002: Plaintext HTTP in production origins
    for field, val in (("httpUnsafeOrigin", unsafe_origin), ("httpSafeOrigin", safe_origin)):
        if val.startswith("http://") and "localhost" not in val and "127.0.0.1" not in val:
            add("CP-002", "HIGH", f"Cleartext HTTP on {field}",
                f"{field}={val!r} exposes E2EE bootstrap assets to MitM tampering.",
                "Serve both main and sandbox origins exclusively over HTTPS with HSTS.")
    # CP-003: Binding directly to 0.0.0.0 without reverse proxy
    if str(cfg.get("httpAddress", "127.0.0.1")) in ("0.0.0.0", "::"):
        add("CP-003", "HIGH", "Public Wildcard Bind Address",
            f"httpAddress={cfg.get('httpAddress')!r} exposes Node.js directly instead of loopback behind Nginx/Caddy.",
            "Set httpAddress to '127.0.0.1' and terminate TLS at a reverse proxy.")
    # CP-004: Security update check disabled
    if cfg.get("blockDailyCheck") is True:
        add("CP-004", "LOW", "Security Update Check Disabled",
            "blockDailyCheck=true disables advisory version checks.",
            "Keep update notifications enabled or track CryptPad security releases out-of-band.")
    # CP-005: Open public registration on private/team instance
    if cfg.get("restrictRegistration") is False:
        add("CP-005", "MEDIUM", "Unrestricted Account Registration",
            "restrictRegistration=false allows arbitrary public account creation and storage consumption.",
            "Enable restrictRegistration or enforce invite tokens / quota limits.")
    # CP-006: Admin keys missing or empty
    admin_keys = cfg.get("adminKeys", [])
    if not admin_keys or admin_keys == "[]":
        add("CP-006", "MEDIUM", "No Admin Keys Configured",
            "adminKeys is empty; instance lacks authenticated administrative controls.",
            "Add Curve25519 admin public keys in config.js.")
    # CP-007: File upload / storage cap excessive (>200MB)
    max_upload = cfg.get("maxUploadSize", 20 * 1024 * 1024)
    if isinstance(max_upload, int) and max_upload > 200 * 1024 * 1024:
        add("CP-007", "MEDIUM", "Excessive maxUploadSize",
            f"maxUploadSize={max_upload} bytes (>200MB) increases DoS/disk-exhaustion risk.",
            "Cap maxUploadSize to <= 100MB and enforce defaultStorageLimit.")
    # CP-008: Verbose debug logging to stdout
    if cfg.get("logToStdout") is True and cfg.get("logLevel") in ("debug", "silly"):
        add("CP-008", "LOW", "Verbose Debug Logging Enabled",
            f"logLevel={cfg.get('logLevel')!r} may emit sensitive request metadata to stdout.",
            "Set logLevel to 'info' or 'warn' in production.")

    sev_weight = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 4}
    score = max(0, 100 - sum(sev_weight[f["severity"]] for f in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}


def self_test():
    insecure = """module.exports = {
        // httpSafeOrigin: 'https://commented-out-sandbox.example.org',
        httpUnsafeOrigin: 'http://pad.example.org',
        httpSafeOrigin: 'http://pad.example.org', /* same origin */
        httpAddress: '0.0.0.0',
        blockDailyCheck: true,
        restrictRegistration: false,
        adminKeys: [
            // commented out key
        ],
        maxUploadSize: 500 * 1024 * 1024,
        logToStdout: true,
        logLevel: 'debug'
    };"""
    parsed_bad = parse_cryptpad_config(insecure)
    assert parsed_bad["maxUploadSize"] == 500 * 1024 * 1024, parsed_bad
    assert parsed_bad["adminKeys"] == [], parsed_bad
    res_bad = audit_config(parsed_bad)
    ids_bad = {f["id"] for f in res_bad["findings"]}
    assert {"CP-001", "CP-002", "CP-003", "CP-004", "CP-005", "CP-006", "CP-007", "CP-008"}.issubset(ids_bad), ids_bad
    assert res_bad["score"] < 40

    hardened = """module.exports = {
        // httpAddress: '0.0.0.0',  // commented-out insecure setting must be ignored
        httpUnsafeOrigin: 'https://pad.example.org',
        httpSafeOrigin: 'https://sandbox.example-static.org',
        httpAddress: '127.0.0.1',
        restrictRegistration: true,
        adminKeys: [
            '[admin@pad.example.org/AbCdEfGhIjKlMnOpQrStUvWxYz]',
        ],
        maxUploadSize: 20 * 1024 * 1024,
        logToStdout: false,
        logLevel: 'warn'
    };"""
    res_ok = audit_config(parse_cryptpad_config(hardened))
    assert res_ok["finding_count"] == 0 and res_ok["score"] == 100, res_ok
    print(f"CRYPTPAD AUDITOR SELF-TEST PASS (V3): insecure_findings={res_bad['finding_count']} (score={res_bad['score']}), hardened_score={res_ok['score']}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], "r", encoding="utf-8") as fh:
            print(json.dumps(audit_config(parse_cryptpad_config(fh.read())), indent=2))
    else:
        self_test()
