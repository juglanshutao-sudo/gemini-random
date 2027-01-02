#!/usr/bin/env python3
"""Ory Oathkeeper config.yaml Offline Security Auditor (11 Deterministic Rules)."""
import argparse, json, sys
import yaml

def get_path(d, path, default=None):
    cur = d
    for k in path:
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur

def _tls_active(cfg, iface):
    tls = get_path(cfg, ["serve", iface, "tls"], {}) or {}
    if not isinstance(tls, dict) or tls.get("enabled") is False:
        return False
    cert = tls.get("cert") or {}
    return bool(isinstance(cert, dict) and (cert.get("path") or cert.get("base64")))

def audit_config(cfg):
    findings = []
    def add(rule_id, sev, msg, fix):
        findings.append({"id": rule_id, "severity": sev, "message": msg, "remediation": fix})

    # OK-01: API bound to wildcard without active TLS
    api_host = str(get_path(cfg, ["serve", "api", "host"], ""))
    if api_host in ("0.0.0.0", "::", "") and not _tls_active(cfg, "api"):
        add("OK-01", "CRITICAL", "Management/Decision API exposed on wildcard interface without active TLS.", "Bind serve.api.host to 127.0.0.1 or enable TLS.")

    # OK-02: Proxy TLS disabled
    if not _tls_active(cfg, "proxy"):
        add("OK-02", "HIGH", "Proxy listener has TLS disabled.", "Configure serve.proxy.tls.cert/key with tls.enabled!=false or terminate TLS in front.")

    # OK-03: CORS wildcard with credentials
    for iface in ("proxy", "api"):
        cors = get_path(cfg, ["serve", iface, "cors"], {}) or {}
        if cors.get("enabled") and "*" in (cors.get("allowed_origins") or []) and cors.get("allow_credentials"):
            add("OK-03", "CRITICAL", f"{iface} CORS allows wildcard '*' with allow_credentials=true.", "Restrict allowed_origins to explicit trusted domains.")

    # OK-04: noop authenticator enabled globally
    if get_path(cfg, ["authenticators", "noop", "enabled"], False):
        add("OK-04", "HIGH", "authenticators.noop is enabled globally.", "Disable noop authenticator unless strictly scoped to public health endpoints.")

    # OK-05: anonymous authenticator enabled
    if get_path(cfg, ["authenticators", "anonymous", "enabled"], False):
        add("OK-05", "MEDIUM", "authenticators.anonymous is enabled.", "Ensure anonymous rules cannot reach protected upstream paths.")

    # OK-06: allow authorizer enabled
    if get_path(cfg, ["authorizers", "allow", "enabled"], False):
        add("OK-06", "HIGH", "authorizers.allow is enabled globally.", "Prefer keto_engine_acp_ory or remote_json for protected routes.")

    # OK-07 & OK-08: JWT authenticator allows insecure none/HS* or plaintext jwks_urls
    jwt_cfg = get_path(cfg, ["authenticators", "jwt"], {}) or {}
    if jwt_cfg.get("enabled"):
        jwt_inner = jwt_cfg.get("config") or {}
        algos = jwt_inner.get("allowed_algorithms") or []
        norm_algos = [str(a).lower() for a in algos]
        if not norm_algos or any(a in ("none", "hs256", "hs384", "hs512") for a in norm_algos):
            add("OK-07", "CRITICAL", "JWT authenticator has missing, 'none', or symmetric HS* allowed_algorithms.", "Explicitly allow asymmetric RS256/ES256/EdDSA only.")
        jwks = jwt_inner.get("jwks_urls") or []
        if any(str(u).startswith("http://") for u in jwks):
            add("OK-08", "HIGH", "JWT jwks_urls uses plaintext HTTP.", "Use HTTPS for all JWKS endpoints.")

    # OK-09: id_token mutator missing jwks_url
    id_mut = get_path(cfg, ["mutators", "id_token"], {}) or {}
    if id_mut.get("enabled"):
        id_inner = id_mut.get("config") or {}
        if not id_inner.get("jwks_url"):
            add("OK-09", "HIGH", "id_token mutator enabled without jwks_url signing key.", "Provide a dedicated JWKS signing key URI.")

    # OK-10: Verbose debug logging leaking tokens
    if str(get_path(cfg, ["log", "level"], "")).lower() in ("debug", "trace") or get_path(cfg, ["log", "leak_sensitive_values"], False):
        add("OK-10", "HIGH", "Sensitive log leakage or debug/trace logging enabled.", "Set log.level=info and log.leak_sensitive_values=false.")

    # OK-11: Access rules loaded over plaintext HTTP
    repos = get_path(cfg, ["access_rules", "repositories"], []) or []
    if any(str(r).startswith("http://") for r in repos):
        add("OK-11", "CRITICAL", "Access rule repository fetched over plaintext HTTP.", "Load access_rules from local file:// or HTTPS.")

    score = max(0, 100 - sum({"CRITICAL":25, "HIGH":15, "MEDIUM":8, "LOW":4}[f["severity"]] for f in findings))
    return {"score": score, "count": len(findings), "findings": findings}

def self_test():
    insecure = {
        "log": {"level": "debug", "leak_sensitive_values": True},
        "serve": {
            "api": {"host": "0.0.0.0", "cors": {"enabled": True, "allowed_origins": ["*"], "allow_credentials": True}},
            "proxy": {"host": "0.0.0.0", "tls": {"enabled": False, "cert": {"path": "/etc/tls/proxy.crt"}}}
        },
        "access_rules": {"repositories": ["http://rules.internal/rules.json"]},
        "authenticators": {"noop": {"enabled": True}, "anonymous": {"enabled": True}, "jwt": {"enabled": True, "config": {"allowed_algorithms": ["HS256"], "jwks_urls": ["http://idp/jwks.json"]}}},
        "authorizers": {"allow": {"enabled": True}},
        "mutators": {"id_token": {"enabled": True, "config": None}}
    }
    res_bad = audit_config(insecure)
    ids_bad = {f["id"] for f in res_bad["findings"]}
    assert len(ids_bad) == 11 and res_bad["score"] == 0, f"Expected 11 findings, got {ids_bad}"

    null_cfg = {"authenticators": {"jwt": {"enabled": True, "config": None}}, "mutators": {"id_token": {"enabled": True, "config": None}}}
    ids_null = {f["id"] for f in audit_config(null_cfg)["findings"]}
    assert "OK-07" in ids_null and "OK-09" in ids_null, f"Null config handling failed: {ids_null}"

    secure = {
        "log": {"level": "info", "leak_sensitive_values": False},
        "serve": {
            "api": {"host": "127.0.0.1", "tls": {"enabled": True, "cert": {"path": "/etc/tls/api.crt"}}},
            "proxy": {"host": "0.0.0.0", "tls": {"enabled": True, "cert": {"path": "/etc/tls/proxy.crt"}}}
        },
        "access_rules": {"repositories": ["file:///etc/oathkeeper/rules.yaml"]},
        "authenticators": {"jwt": {"enabled": True, "config": {"allowed_algorithms": ["RS256"], "jwks_urls": ["https://idp.example.com/.well-known/jwks.json"]}}},
        "mutators": {"id_token": {"enabled": True, "config": {"jwks_url": "file:///etc/oathkeeper/jwks.json"}}}
    }
    res_ok = audit_config(secure)
    assert res_ok["count"] == 0 and res_ok["score"] == 100, f"Expected 0 findings, got {res_ok}"
    print(f"P05 OATHKEEPER SELF-TEST PASS (insecure={res_bad['count']} findings/score={res_bad['score']}, secure={res_ok['count']} findings/score={res_ok['score']})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Ory Oathkeeper config.yaml Security Auditor")
    ap.add_argument("file", nargs="?", help="Path to Oathkeeper config.yaml")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.file:
        self_test()
    else:
        with open(args.file, "r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
        print(json.dumps(audit_config(data), indent=2, ensure_ascii=False))
