#!/usr/bin/env python3
"""Offline security auditor for GoToSocial config.yaml (Fediverse ActivityPub server)."""
from __future__ import annotations
import argparse, json, re, sys
from pathlib import Path
from typing import Any, Dict, List

try:
    import yaml
except ImportError:
    yaml = None

SEVERITY_WEIGHT = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 4}
WEAK_SECRETS = {"", "changeme", "secret", "password", "test", "example", "your-secret", "oidc-secret"}

def _strip_comment(val: str) -> str:
    in_s = in_d = False
    esc = False
    out = []
    for ch in val:
        if esc:
            out.append(ch); esc = False; continue
        if ch == "\\" and in_d:
            out.append(ch); esc = True; continue
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d:
            break
        out.append(ch)
    return "".join(out).strip()

def _parse_scalar(raw: str) -> Any:
    s = _strip_comment(raw)
    if (len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"')):
        inner = s[1:-1]
        if s[0] == '"':
            inner = inner.replace('\\"', '"').replace("\\\\", "\\")
        return inner
    low = s.lower()
    if low in ("true", "yes", "on"): return True
    if low in ("false", "no", "off"): return False
    if low in ("null", "~", ""): return None
    if re.fullmatch(r"-?\d+", s): return int(s)
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1]
        items, buf, in_q = [], [], None
        for ch in inner:
            if in_q:
                buf.append(ch)
                if ch == in_q:
                    in_q = None
            elif ch in ("'", '"'):
                in_q = ch
                buf.append(ch)
            elif ch == ",":
                tok = "".join(buf).strip()
                if tok:
                    items.append(tok)
                buf = []
            else:
                buf.append(ch)
        tok = "".join(buf).strip()
        if tok:
            items.append(tok)
        return [_parse_scalar(x) for x in items]
    return s

def parse_yaml_config(text: str) -> Dict[str, Any]:
    if yaml is not None:
        try:
            data = yaml.safe_load(text)
        except Exception:
            return {}
        if data is None:
            return {}
        if isinstance(data, dict):
            return {str(k).strip().lower(): v for k, v in data.items()}
        return {}
    # Fallback flat+list YAML parser
    cfg: Dict[str, Any] = {}
    cur_list_key = None
    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if cur_list_key and re.match(r"^\s+-\s+", line):
            item = re.sub(r"^\s+-\s+", "", line)
            cfg[cur_list_key].append(_parse_scalar(item))
            continue
        cur_list_key = None
        if ":" in line and not line[0].isspace():
            k, v = line.split(":", 1)
            key = k.strip().lower()
            v_clean = _strip_comment(v)
            if v_clean == "":
                cfg[key] = []
                cur_list_key = key
            else:
                cfg[key] = _parse_scalar(v)
    return cfg

def _as_bool(val: Any, default: bool = False) -> bool:
    if isinstance(val, bool): return val
    if isinstance(val, (int, float)): return val != 0
    if isinstance(val, str):
        low = val.strip().lower()
        if low in ("true", "1", "yes", "on"): return True
        if low in ("false", "0", "no", "off"): return False
    return default

def audit_gotosocial_config(text: str) -> Dict[str, Any]:
    cfg = parse_yaml_config(text)
    findings: List[Dict[str, str]] = []

    def add(rule_id: str, severity: str, key: str, message: str, remediation: str):
        findings.append({
            "id": rule_id, "severity": severity, "key": key,
            "message": message, "remediation": remediation,
        })

    if not cfg:
        return {"score": 100, "grade": "A", "finding_count": 0, "findings": [], "parsed_keys": 0}

    # 1. protocol
    proto = str(cfg.get("protocol", "https")).strip().lower()
    if proto != "https":
        add("GTS-001", "CRITICAL", "protocol",
            f"Federation protocol is '{proto}' instead of 'https'; ActivityPub HTTP signatures and OAuth tokens are exposed.",
            "Set `protocol: https` in production.")

    # 2. bind-address without TLS
    bind_addr = str(cfg.get("bind-address", "0.0.0.0")).strip().lower()
    le_enabled = _as_bool(cfg.get("lets-encrypt-enabled"), False)
    tls_cert = str(cfg.get("tls-certificate-chain") or "").strip()
    if bind_addr in ("0.0.0.0", "::", "") and not le_enabled and not tls_cert:
        add("GTS-002", "HIGH", "bind-address",
            f"Server binds to '{bind_addr or '0.0.0.0'}' without Let's Encrypt or TLS certificate configured; plain HTTP listener exposed on all interfaces.",
            "Bind to `127.0.0.1` behind a TLS reverse proxy, or enable `lets-encrypt-enabled: true` / `tls-certificate-chain`.")

    # 3. db-tls-mode for remote postgres
    db_type = str(cfg.get("db-type", "sqlite")).strip().lower()
    db_addr = str(cfg.get("db-address", "")).strip().lower()
    db_host = db_addr
    if db_host.startswith("[") and "]" in db_host:
        db_host = db_host[1:db_host.index("]")]
    elif db_host.count(":") == 1 and not db_host.startswith("/"):
        db_host = db_host.split(":", 1)[0]
    db_tls = str(cfg.get("db-tls-mode", "disable")).strip().lower()
    is_local_db = db_host in ("", "localhost", "127.0.0.1", "::1") or db_host.startswith("/")
    if db_type == "postgres" and not is_local_db and db_tls in ("disable", "allow", ""):
        add("GTS-003", "HIGH", "db-tls-mode",
            f"Remote PostgreSQL host '{db_addr}' uses insecure db-tls-mode='{db_tls}'.",
            "Set `db-tls-mode: require` or `verify-full` with CA certificate.")

    # 4. OIDC secret strength
    oidc_on = _as_bool(cfg.get("oidc-enabled"), False)
    if oidc_on:
        secret = str(cfg.get("oidc-client-secret") or "").strip()
        if secret.lower() in WEAK_SECRETS or len(secret) < 16:
            add("GTS-004", "CRITICAL", "oidc-client-secret",
                "OIDC is enabled with a missing, placeholder, or short (<16 char) client secret.",
                "Provision a high-entropy >=32-char OIDC client secret via environment variable GTS_OIDC_CLIENT_SECRET.")

    # 5. Open registration + approval
    reg_open = _as_bool(cfg.get("accounts-registration-open"), False)
    approval_req = _as_bool(cfg.get("accounts-approval-required"), True)
    if reg_open and not approval_req:
        add("GTS-005", "HIGH", "accounts-registration-open",
            "Open account registration is enabled without manual admin approval, risking spam and federation defederation.",
            "Set `accounts-registration-open: false` or `accounts-approval-required: true`.")

    # 6. trusted-proxies wildcard
    proxies = cfg.get("trusted-proxies", [])
    if isinstance(proxies, str):
        proxies = [proxies]
    if isinstance(proxies, list):
        for p in proxies:
            ps = str(p).strip()
            if ps in ("0.0.0.0/0", "::/0", "*"):
                add("GTS-006", "HIGH", "trusted-proxies",
                    f"Wildcard CIDR '{ps}' in trusted-proxies lets any client spoof X-Forwarded-For and bypass rate limits.",
                    "Restrict `trusted-proxies` to exact reverse proxy loopback/LAN CIDRs (e.g., `127.0.0.1/32`).")
                break

    # 7. log-level trace/debug
    log_lvl = str(cfg.get("log-level", "info")).strip().lower()
    if log_lvl in ("trace", "debug"):
        add("GTS-007", "MEDIUM", "log-level",
            f"Verbose log-level='{log_lvl}' may leak bearer tokens, session cookies, or private DM payloads to logs.",
            "Set `log-level: info` or `warn` in production.")

    # 8. advanced-cookies-samesite
    samesite = str(cfg.get("advanced-cookies-samesite", "lax")).strip().lower()
    if samesite == "none":
        add("GTS-008", "MEDIUM", "advanced-cookies-samesite",
            "Session cookies use SameSite=none, increasing cross-site request forgery exposure.",
            "Use `advanced-cookies-samesite: lax` or `strict`.")

    penalty = sum(SEVERITY_WEIGHT[f["severity"]] for f in findings)
    score = max(0, 100 - penalty)
    grade = "A" if score >= 90 else "B" if score >= 75 else "C" if score >= 55 else "D" if score >= 35 else "F"
    return {
        "score": score, "grade": grade,
        "finding_count": len(findings), "findings": findings,
        "parsed_keys": len(cfg),
    }

def run_self_tests() -> None:
    hardened = """
protocol: https
bind-address: 127.0.0.1
db-type: postgres
db-address: db.internal.example
db-tls-mode: verify-full
oidc-enabled: true
oidc-client-secret: "9f8e7d6c5b4a3210fedcba9876543210"
accounts-registration-open: false
accounts-approval-required: true
trusted-proxies:
  - 127.0.0.1/32
  - ::1/128
log-level: info
advanced-cookies-samesite: lax
"""
    r_ok = audit_gotosocial_config(hardened)
    assert r_ok["finding_count"] == 0 and r_ok["score"] == 100, f"Expected clean hardened config: {r_ok}"

    insecure = """
protocol: http
bind-address: 0.0.0.0
lets-encrypt-enabled: false
db-type: postgres
db-address: 10.20.30.40
db-tls-mode: disable
oidc-enabled: true
oidc-client-secret: changeme
accounts-registration-open: true
accounts-approval-required: false
trusted-proxies: ["0.0.0.0/0"]
log-level: debug
advanced-cookies-samesite: none
"""
    r_bad = audit_gotosocial_config(insecure)
    ids = {f["id"] for f in r_bad["findings"]}
    expected = {f"GTS-00{i}" for i in range(1, 9)}
    assert ids == expected, f"Mismatch: {ids} vs {expected}"
    assert r_bad["grade"] == "F"

    r_empty = audit_gotosocial_config("# only comments\n")
    assert r_empty["finding_count"] == 0 and r_empty["parsed_keys"] == 0
    print(f"GTS_AUDIT_PASS: hardened={r_ok['score']} insecure={r_bad['score']}({len(ids)} findings) empty=OK")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("config", nargs="?")
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args()
    if args.test or not args.config:
        run_self_tests()
    else:
        res = audit_gotosocial_config(Path(args.config).read_text(encoding="utf-8"))
        print(json.dumps(res, indent=2, ensure_ascii=False))
