#!/usr/bin/env python3
"""OAuth 2.0 JAR (RFC 9101) Offline Request Object Security Debugger (P08)."""
import argparse
import base64
import ipaddress
import json
import math
import socket
import time
from urllib.parse import urlparse

ALLOWED_ALGS = {"RS256", "RS384", "RS512", "PS256", "PS384", "PS512", "ES256", "ES384", "ES512", "EdDSA"}
CGNAT_NET = ipaddress.ip_network("100.64.0.0/10")


def b64url_decode_canonical(seg: str) -> bytes:
    if not seg or "=" in seg:
        raise ValueError("Non-canonical Base64URL segment (contains padding or empty)")
    rem = len(seg) % 4
    if rem == 1:
        raise ValueError("Invalid Base64URL length")
    padded = seg + ("=" * ((4 - rem) % 4))
    raw = base64.urlsafe_b64decode(padded.encode("ascii"))
    if base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=") != seg:
        raise ValueError("Non-canonical Base64URL encoding (trailing bits)")
    return raw


def _is_private_or_ssrf_host(host: str) -> bool:
    h = host.strip().lower().strip("[]")
    if h in ("localhost", "127.0.0.1", "::1", "0.0.0.0", "::") or h.endswith(".internal"):
        return True
    ip = None
    try:
        ip = ipaddress.ip_address(h)
    except ValueError:
        try:
            packed = socket.inet_aton(h)
            ip = ipaddress.IPv4Address(packed)
        except OSError:
            ip = None
    if ip is not None:
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
            ip = ip.ipv4_mapped
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_unspecified or ip.is_multicast:
            return True
        if isinstance(ip, ipaddress.IPv4Address) and ip in CGNAT_NET:
            return True
    return False


def audit_jar(token: str = "", request_uri: str = "", expected_aud: str = "", expected_client_id: str = "", now: int | None = None) -> dict:
    findings = []
    now_ts = int(time.time()) if now is None else now

    def add(rid: str, sev: str, msg: str, fix: str):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    if request_uri:
        try:
            u = urlparse(request_uri)
        except ValueError:
            u = None
        if u is None or u.scheme.lower() != "https":
            add("JAR-09", "CRITICAL", f"request_uri must use HTTPS ({request_uri}).", "Serve request_uri strictly over HTTPS (RFC 9101 §5.2).")
        if u is not None and u.hostname and _is_private_or_ssrf_host(u.hostname):
            add("JAR-10", "CRITICAL", f"request_uri points to loopback/private host ({u.hostname}) — SSRF risk.", "Block private/link-local/CGNAT CIDRs and require pre-registered request_uri prefixes.")

    header, payload = {}, {}
    if token:
        parts = token.split(".")
        if len(parts) != 3:
            add("JAR-01", "CRITICAL", "Request Object is not a 3-part JWS.", "Sign the RFC 9101 Request Object as a JWS (header.payload.signature).")
        else:
            try:
                h_obj = json.loads(b64url_decode_canonical(parts[0]).decode("utf-8"))
                p_obj = json.loads(b64url_decode_canonical(parts[1]).decode("utf-8"))
                if not isinstance(h_obj, dict) or not isinstance(p_obj, dict):
                    raise ValueError("JWT header and payload must be JSON objects")
                header, payload = h_obj, p_obj
            except Exception as e:
                add("JAR-01", "CRITICAL", f"Malformed or non-canonical JWT encoding: {e}", "Encode header/payload using canonical Base64URL without '=' padding.")
                header, payload = {}, {}

            alg = str(header.get("alg", ""))
            if alg.lower() == "none" or alg not in ALLOWED_ALGS:
                add("JAR-02", "CRITICAL", f"Disallowed or insecure JWS alg='{alg}'.", "Use asymmetric RS256/PS256/ES256/EdDSA; reject alg=none and symmetric HS*.")

            if header.get("typ") != "oauth-authz-req+jwt":
                add("JAR-03", "MEDIUM", f"Explicit typ header is '{header.get('typ')}' instead of 'oauth-authz-req+jwt'.", "Set typ='oauth-authz-req+jwt' to prevent cross-JWT confusion (RFC 9101 §10.8).")

            if not parts[2]:
                add("JAR-04", "CRITICAL", "Empty JWS signature segment.", "Sign Request Object with client's asymmetric private key.")
            else:
                try:
                    b64url_decode_canonical(parts[2])
                except Exception as e:
                    add("JAR-04", "CRITICAL", f"Non-canonical JWS signature segment: {e}", "Encode JWS signature with canonical Base64URL without '=' padding.")

            for req_claim in ("iss", "aud", "client_id", "response_type", "redirect_uri"):
                if not payload.get(req_claim):
                    add("JAR-05", "HIGH", f"Missing required JAR claim '{req_claim}'.", f"Include '{req_claim}' inside the signed Request Object.")

            if "request" in payload or "request_uri" in payload:
                add("JAR-06", "HIGH", "Nested 'request' or 'request_uri' claim inside Request Object (RFC 9101 §4).", "Remove nested request/request_uri claims.")

            exp = payload.get("exp")
            if isinstance(exp, bool) or not isinstance(exp, (int, float)) or not math.isfinite(exp):
                add("JAR-07", "HIGH", "Missing finite numeric 'exp' claim (replay window unbounded).", "Include a short-lived exp (<= 5 min) and unique jti.")
            elif exp < now_ts:
                add("JAR-07", "HIGH", f"Request Object expired (exp={exp} < now={now_ts}).", "Mint a fresh short-lived Request Object.")
            elif exp - now_ts > 600:
                add("JAR-07", "MEDIUM", f"Request Object lifetime exceeds 10 minutes ({int(exp - now_ts)}s).", "Keep exp <= 300 seconds.")

            if not payload.get("jti"):
                add("JAR-08", "MEDIUM", "Missing 'jti' replay-protection nonce.", "Include a unique jti per authorization request.")

            if expected_client_id and (payload.get("iss") != expected_client_id or payload.get("client_id") != expected_client_id):
                add("JAR-11", "CRITICAL", "iss/client_id mismatch with expected_client_id.", "Ensure iss == client_id == registered client identifier.")

            if expected_aud:
                tok_aud = payload.get("aud")
                aud_match = (tok_aud == expected_aud) or (isinstance(tok_aud, list) and expected_aud in tok_aud)
                if not aud_match:
                    add("JAR-12", "HIGH", f"aud='{tok_aud}' does not match expected AS issuer '{expected_aud}'.", "Set aud to the Authorization Server's exact issuer URL.")

    weights = {"CRITICAL": 30, "HIGH": 18, "MEDIUM": 8, "LOW": 4}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"score": score, "finding_count": len(findings), "header": header, "payload": payload, "findings": findings}


def _mk_jwt(h: dict, p: dict, sig: str = "c2lnbmF0dXJlX2J5dGVz") -> str:
    enc = lambda d: base64.urlsafe_b64encode(json.dumps(d, separators=(",", ":")).encode()).decode().rstrip("=")
    return f"{enc(h)}.{enc(p)}.{sig}"


def self_test():
    now = 1767200000
    bad_tok = _mk_jwt({"alg": "none", "typ": "JWT"}, {"iss": "wrong", "aud": "https://other.as", "client_id": "app1", "request_uri": "https://nested", "exp": True}, sig="")
    r_bad = audit_jar(bad_tok, request_uri="http://169.254.169.254/latest", expected_aud="https://as.example.com", expected_client_id="app1", now=now)
    assert r_bad["finding_count"] >= 9 and r_bad["score"] == 0, f"Expected >=9 findings, got {r_bad}"

    # Verify CGNAT, shorthand 127.1, and IPv6 SSRF detection
    for ssrf_u in ("https://100.64.0.1/r", "https://127.1/r", "https://[::1]/r", "https://0.0.0.0/r"):
        r_s = audit_jar("", request_uri=ssrf_u, now=now)
        assert any(f["id"] == "JAR-10" for f in r_s["findings"]), f"Missed SSRF on {ssrf_u}"

    good_tok = _mk_jwt(
        {"alg": "ES256", "typ": "oauth-authz-req+jwt", "kid": "k1"},
        {"iss": "app1", "aud": ["https://as.example.com"], "client_id": "app1", "response_type": "code",
         "redirect_uri": "https://app.example.com/cb", "exp": now + 180, "jti": "nonce-9f8e7d6c"}
    )
    r_ok = audit_jar(good_tok, request_uri="https://app.example.com/jar/req1.jwt", expected_aud="https://as.example.com", expected_client_id="app1", now=now)
    assert r_ok["finding_count"] == 0 and r_ok["score"] == 100, f"Expected clean audit, got {r_ok}"
    print(f"OAUTH-JAR SELF-TEST PASS: bad_findings={r_bad['finding_count']} (score={r_bad['score']}), ok_findings={r_ok['finding_count']} (score={r_ok['score']})")


def main():
    ap = argparse.ArgumentParser(description="OAuth 2.0 JAR (RFC 9101) offline security debugger")
    ap.add_argument("--token", default="")
    ap.add_argument("--request-uri", default="")
    ap.add_argument("--aud", default="")
    ap.add_argument("--client-id", default="")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    print(json.dumps(audit_jar(args.token, args.request_uri, args.aud, args.client_id), indent=2))


if __name__ == "__main__":
    main()
