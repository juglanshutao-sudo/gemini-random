#!/usr/bin/env python3
"""Kong API Gateway Declarative (kong.yml) Security Auditor."""
import argparse, json, sys
from dataclasses import asdict, dataclass
from typing import Dict, List, Set, Tuple
from urllib.parse import urlparse
import yaml

AUTH_PLUGINS = {"jwt", "oauth2", "key-auth", "basic-auth", "hmac-auth", "openid-connect", "mtls-auth", "ldap-auth"}
SAFE_REDIRECT_CODES = {301, 302, 307, 308}

@dataclass
class Finding:
    rule_id: str
    severity: str
    target: str
    message: str
    remediation: str

def _is_loopback_host(url: str, host: str) -> bool:
    candidates = []
    if url:
        try:
            h = (urlparse(url).hostname or "").lower()
            if h:
                candidates.append(h)
        except ValueError:
            pass
    if host:
        candidates.append(host.strip().lower().strip("[]"))
    return bool(candidates) and all(c in ("127.0.0.1", "localhost", "::1") for c in candidates)

def _inspect_plugins(plugins, scope_label: str, findings: List[Finding]) -> Tuple[Set[str], bool]:
    active: Set[str] = set()
    has_anon_bypass = False
    for p in (plugins or []):
        if not isinstance(p, dict) or not p.get("enabled", True):
            continue
        pname = str(p.get("name") or "")
        cfg = p.get("config") or {}
        if pname == "cors":
            origins = cfg.get("origins") or []
            if "*" in origins and cfg.get("credentials") is True:
                findings.append(Finding("KONG-003", "CRITICAL", f"{scope_label}:cors", f"{scope_label} CORS allows wildcard origin '*' with credentials: true.", "Restrict origins to explicit trusted domains."))
        if pname in AUTH_PLUGINS:
            active.add(pname)
            if cfg.get("anonymous"):
                has_anon_bypass = True
                findings.append(Finding("KONG-005", "HIGH", f"{scope_label}:{pname}", f"Auth plugin '{pname}' sets config.anonymous, allowing unauthenticated bypass.", "Remove config.anonymous or isolate public endpoints on a separate route."))
    return active, has_anon_bypass

def audit_kong(yaml_text: str) -> List[Finding]:
    data = yaml.safe_load(yaml_text)
    if not isinstance(data, dict):
        return []
    findings: List[Finding] = []
    global_auth, _ = _inspect_plugins(data.get("plugins"), "global", findings)

    svc_auth_map: Dict[str, Set[str]] = {}
    for svc in (data.get("services") or []):
        if not isinstance(svc, dict):
            continue
        sname = svc.get("name", "unnamed-service")
        url = str(svc.get("url") or "")
        proto = str(svc.get("protocol") or "").lower()
        host = str(svc.get("host") or "").lower()
        if (url.lower().startswith("http://") or proto == "http") and not _is_loopback_host(url, host):
            findings.append(Finding("KONG-001", "HIGH", f"service:{sname}", f"Service '{sname}' forwards upstream traffic over cleartext HTTP.", "Switch upstream protocol/url to https://."))
        if svc.get("tls_verify") is False:
            findings.append(Finding("KONG-002", "CRITICAL", f"service:{sname}", f"Service '{sname}' sets tls_verify: false.", "Enable tls_verify: true and set ca_certificates."))

        svc_auth, _ = _inspect_plugins(svc.get("plugins"), f"service:{sname}", findings)
        svc_auth_map[sname] = svc_auth

        for rt in (svc.get("routes") or []):
            if not isinstance(rt, dict):
                continue
            _audit_route(rt, global_auth | svc_auth, findings)

    # Also inspect top-level routes referencing services by name
    for rt in (data.get("routes") or []):
        if not isinstance(rt, dict):
            continue
        svc_ref = rt.get("service")
        sname = svc_ref.get("name", "") if isinstance(svc_ref, dict) else str(svc_ref or "")
        _audit_route(rt, global_auth | svc_auth_map.get(sname, set()), findings)

    cred_specs = [
        ("keyauth_credentials", "key", "key-auth"),
        ("basicauth_credentials", "password", "basic-auth"),
        ("jwt_secrets", "secret", "jwt"),
        ("hmacauth_credentials", "secret", "hmac-auth"),
        ("oauth2_credentials", "client_secret", "oauth2"),
    ]
    for cons in (data.get("consumers") or []):
        if not isinstance(cons, dict):
            continue
        cname = cons.get("username", "consumer")
        for list_key, secret_field, label in cred_specs:
            for item in (cons.get(list_key) or []):
                if isinstance(item, dict):
                    val = item.get(secret_field)
                    if val and not str(val).startswith("{vault://"):
                        findings.append(Finding("KONG-006", "HIGH", f"consumer:{cname}:{label}", f"Hardcoded plaintext {label} '{secret_field}' in kong.yml.", "Reference secret via Kong Vault ({vault://...})."))

    return findings

def _audit_route(rt: dict, inherited_auth: Set[str], findings: List[Finding]) -> None:
    rname = rt.get("name", "unnamed-route")
    r_protos = [str(x).lower() for x in (rt.get("protocols") or ["http", "https"])]
    redirect_code = rt.get("https_redirect_status_code")
    if "http" in r_protos and redirect_code not in SAFE_REDIRECT_CODES:
        findings.append(Finding("KONG-004", "MEDIUM", f"route:{rname}", f"Route '{rname}' accepts unencrypted 'http' protocol without HTTPS redirect.", "Restrict route protocols to ['https'] or enable https_redirect_status_code: 301."))
    rt_auth, _ = _inspect_plugins(rt.get("plugins"), f"route:{rname}", findings)
    if not (inherited_auth | rt_auth):
        findings.append(Finding("KONG-005", "HIGH", f"route:{rname}", f"Route '{rname}' has no authentication plugin configured.", "Attach jwt, oauth2, key-auth, or mtls-auth plugin."))

def run_self_test() -> int:
    hardened = """
_format_version: "3.0"
services:
  - name: payments-api
    url: https://payments.internal:8443
    tls_verify: true
    plugins:
      - name: jwt
    routes:
      - name: pay-v1
        protocols: ["http", "https"]
        https_redirect_status_code: 301
        paths: ["/v1/pay"]
consumers:
  - username: partner-a
    keyauth_credentials:
      - key: "{vault://env/partner_a_key}"
    jwt_secrets:
      - key: issuer-a
        secret: "{vault://env/partner_a_jwt}"
"""
    vuln = """
_format_version: "3.0"
services:
  - name: orders-api
    url: http://localhost.attacker.local:8080
    tls_verify: false
    routes:
      - name: orders-open
        protocols: ["http", "https"]
        paths: ["/orders"]
        plugins:
          - name: cors
            config:
              origins: ["*"]
              credentials: true
          - name: jwt
            config:
              anonymous: guest-user
consumers:
  - username: legacy
    jwt_secrets:
      - key: issuer-bad
        secret: "plain-jwt-secret-1234"
"""
    f1 = audit_kong(hardened)
    assert len(f1) == 0, f"Hardened failed: {f1}"
    f2 = audit_kong(vuln)
    ids = {f.rule_id for f in f2}
    assert {"KONG-001", "KONG-002", "KONG-003", "KONG-004", "KONG-005", "KONG-006"}.issubset(ids), f"Missing: {ids}"
    print("SELF-TEST PASSED: 2/2 Kong DB-less security audit suites verified (incl. route CORS, anonymous bypass, JWT secrets, HTTPS redirect).")
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    text = open(args.file, encoding="utf-8").read() if args.file else sys.stdin.read()
    res = audit_kong(text)
    if args.json:
        print(json.dumps([asdict(x) for x in res], indent=2, ensure_ascii=False))
    else:
        for f in res:
            print(f"[{f.severity}] {f.rule_id} ({f.target}): {f.message}")
    sys.exit(1 if any(f.severity in ("CRITICAL", "HIGH") for f in res) else 0)

if __name__ == "__main__":
    main()
