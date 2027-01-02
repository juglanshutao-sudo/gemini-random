#!/usr/bin/env python3
"""Offline security auditor for Vouch Proxy config.yml (Nginx auth_request SSO)."""
import argparse
import json
import re
import sys

WEAK_SECRETS = {"", "changeme", "secret", "vouch", "password", "default", "replace_me", "your_jwt_secret"}


def _clean_val(raw: str) -> str:
    raw = raw.strip()
    if not raw:
        return ""
    if raw[0] == '"':
        out, i, escaped = [], 1, False
        while i < len(raw):
            ch = raw[i]
            if escaped:
                out.append(ch)
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                return "".join(out)
            else:
                out.append(ch)
            i += 1
        return "".join(out)
    if raw[0] == "'":
        out, i = [], 1
        while i < len(raw):
            if raw[i] == "'":
                if i + 1 < len(raw) and raw[i + 1] == "'":
                    out.append("'")
                    i += 2
                    continue
                return "".join(out)
            out.append(raw[i])
            i += 1
        return "".join(out)
    m = re.search(r"\s+#", raw)
    return (raw[: m.start()] if m else raw).strip()


def _parse_flow_list(raw: str):
    s = raw.strip()
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if not inner:
            return []
        return [_clean_val(part) for part in inner.split(",") if _clean_val(part)]
    return None


def parse_vouch_yaml(text: str) -> dict:
    flat = {}
    lists = {}
    stack = []
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        norm = raw.replace("\t", "  ")
        indent = len(norm) - len(norm.lstrip(" "))
        stripped = norm.strip()
        if stripped.startswith("- "):
            if stack:
                path = ".".join(k for _, k in stack)
                lists.setdefault(path, []).append(_clean_val(stripped[2:]))
            continue
        if ":" not in stripped:
            continue
        key, val = stripped.split(":", 1)
        key = key.strip()
        while stack and stack[-1][0] >= indent:
            stack.pop()
        stack.append((indent, key))
        path = ".".join(k for _, k in stack)
        flow = _parse_flow_list(val)
        if flow is not None:
            lists[path] = flow
            continue
        val_clean = _clean_val(val)
        if val_clean != "":
            flat[path] = val_clean
    return {"scalars": flat, "lists": lists}


def _is_true(v: str) -> bool:
    return v.strip().lower() in ("true", "yes", "1", "on")


def _is_false(v: str) -> bool:
    return v.strip().lower() in ("false", "no", "0", "off")


def audit_vouch_config(text: str) -> dict:
    parsed = parse_vouch_yaml(text)
    sc = parsed["scalars"]
    ls = parsed["lists"]
    findings = []

    def add(rule_id, severity, key, message, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "key": key,
            "message": message, "remediation": remediation,
        })

    # VP-001: testing mode enabled
    if _is_true(sc.get("vouch.testing", "false")):
        add("VP-001", "HIGH", "vouch.testing",
            "vouch.testing is true, relaxing security checks for local debugging.",
            "Set vouch.testing: false in production.")

    # VP-002: allowAllUsers enabled
    allow_all = _is_true(sc.get("vouch.allowAllUsers", "false"))
    if allow_all:
        add("VP-002", "CRITICAL", "vouch.allowAllUsers",
            "vouch.allowAllUsers is true, granting SSO access to any user from the identity provider.",
            "Disable allowAllUsers and restrict access via vouch.domains, whiteList, or team/org rules.")

    # VP-003: Weak JWT secret
    jwt_sec = sc.get("vouch.jwt.secret", "")
    if jwt_sec.lower() in WEAK_SECRETS or len(jwt_sec) < 32:
        add("VP-003", "CRITICAL", "vouch.jwt.secret",
            f"vouch.jwt.secret is weak or shorter than 32 characters (len={len(jwt_sec)}).",
            "Generate a random >=32-byte secret for vouch.jwt.secret.")

    # VP-004: Cookie Secure flag disabled
    if _is_false(sc.get("vouch.cookie.secure", "true")):
        add("VP-004", "HIGH", "vouch.cookie.secure",
            "vouch.cookie.secure is false, exposing JWT session cookies over HTTP.",
            "Set vouch.cookie.secure: true and serve Vouch over HTTPS.")

    # VP-005: Cookie HttpOnly flag disabled
    if _is_false(sc.get("vouch.cookie.httpOnly", "true")):
        add("VP-005", "HIGH", "vouch.cookie.httpOnly",
            "vouch.cookie.httpOnly is false, allowing XSS scripts to read session JWT cookies.",
            "Set vouch.cookie.httpOnly: true.")

    # VP-006: publicAccess enabled
    if _is_true(sc.get("vouch.publicAccess", "false")):
        add("VP-006", "HIGH", "vouch.publicAccess",
            "vouch.publicAccess is true, permitting unauthenticated pass-through on protected routes.",
            "Set vouch.publicAccess: false unless anonymous fallback is strictly required.")

    # VP-007: Exposed 0.0.0.0 or :: listener without TLS
    listen_addr = sc.get("vouch.listen", "").strip()
    if listen_addr in ("0.0.0.0", "::") and not sc.get("vouch.tls.cert", ""):
        add("VP-007", "MEDIUM", "vouch.listen",
            f"Vouch binds {listen_addr} without native TLS certificate.",
            "Bind vouch.listen to 127.0.0.1 behind Nginx TLS or configure vouch.tls.")

    # VP-008: Weak or missing OAuth client_secret
    cs = sc.get("oauth.client_secret", "")
    if cs.lower() in WEAK_SECRETS or len(cs) < 12:
        add("VP-008", "HIGH", "oauth.client_secret",
            "OAuth client_secret is missing, placeholder, or shorter than 12 chars.",
            "Provide the production OAuth client secret via config or secure secret injection.")

    # VP-009: No domain/whitelist/team/org restriction when allowAllUsers is false
    has_scope = any([
        ls.get("vouch.domains"),
        ls.get("vouch.whiteList"),
        ls.get("vouch.team"),
        ls.get("vouch.org"),
        sc.get("vouch.team"),
        sc.get("vouch.org"),
    ])
    if not allow_all and not has_scope:
        add("VP-009", "MEDIUM", "vouch.domains",
            "Neither vouch.domains, vouch.whiteList, nor vouch.team/org is configured.",
            "Specify explicit allowed email domains, user whitelist, or team/org entries.")

    sev_w = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(sev_w[f["severity"]] for f in findings))
    return {"score": score, "passed": len(findings) == 0, "finding_count": len(findings), "findings": findings}


def run_self_test():
    bad = """
vouch:
  listen: "::"
  testing: true
  allowAllUsers: true
  publicAccess: true
  jwt:
    secret: changeme
  cookie:
    secure: false
    httpOnly: false
oauth:
  provider: oidc
  client_secret: secret
"""
    r_bad = audit_vouch_config(bad)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    expected = {"VP-001", "VP-002", "VP-003", "VP-004", "VP-005", "VP-006", "VP-007", "VP-008"}
    assert ids == expected, f"Expected {expected}, got {ids}"

    # Verify VP-009 triggers when allowAllUsers is false and no domains/whiteList/team/org
    no_scope = """
vouch:
  listen: 127.0.0.1
  testing: false
  allowAllUsers: false
  publicAccess: false
  jwt:
    secret: "K9$mP2xL8#vQ4!wN7@zT1^bY6&cH3*dR5"
  cookie:
    secure: true
    httpOnly: true
oauth:
  provider: oidc
  client_secret: "prod_oidc_secret_9f8e7d6c5b4a"
"""
    r_ns = audit_vouch_config(no_scope)
    assert {f["rule_id"] for f in r_ns["findings"]} == {"VP-009"}, f"Expected VP-009, got {r_ns}"

    # Verify inline YAML flow list syntax passes without false positive
    good_flow = """
vouch:
  listen: 127.0.0.1
  testing: false
  allowAllUsers: false
  publicAccess: false
  domains: [corp.example.org, "eng.example.org"]
  jwt:
    secret: "K9$mP2xL8#vQ4!wN7@zT1^bY6&cH3*dR5"
  cookie:
    secure: true
    httpOnly: true
oauth:
  provider: oidc
  client_secret: "prod_oidc_secret_9f8e7d6c5b4a"
"""
    r_ok = audit_vouch_config(good_flow)
    assert r_ok["passed"] and r_ok["score"] == 100, f"Expected pass, got {r_ok}"
    print("VOUCH PROXY AUDITOR SELF-TEST PASS (9 rules + VP-009 + inline flow lists + IPv6 ::)")


def main():
    ap = argparse.ArgumentParser(description="Audit Vouch Proxy config.yml.")
    ap.add_argument("file", nargs="?", help="Path to config.yml")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.file:
        ap.error("Provide config.yml path or --self-test")
    with open(args.file, "r", encoding="utf-8") as fh:
        res = audit_vouch_config(fh.read())
    print(json.dumps(res, indent=2))
    sys.exit(0 if res["passed"] else 1)


if __name__ == "__main__":
    main()
