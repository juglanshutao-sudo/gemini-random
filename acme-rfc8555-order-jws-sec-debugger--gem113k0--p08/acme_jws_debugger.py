#!/usr/bin/env python3
"""Offline RFC 8555 ACME JWS Flattened Envelope & Certificate Order Security Debugger."""
from __future__ import annotations
import argparse, base64, json, re
from datetime import datetime
from pathlib import Path
from typing import Any

ALLOWED_ALGS = {"ES256", "ES384", "ES512", "RS256", "RS384", "RS512", "PS256", "PS384", "PS512", "EdDSA"}
PRIVATE_JWK_FIELDS = {"d", "p", "q", "dp", "dq", "qi", "oth", "k"}
B64URL_RE = re.compile(r"^[A-Za-z0-9_-]+$")
JWK_ONLY_ENDPOINTS = ("new-acct", "newacct", "new-account", "newaccount", "revoke-cert", "revokecert")

def b64url_decode_json(seg: str) -> Any:
    if seg == "":
        return ""
    if not B64URL_RE.match(seg):
        raise ValueError("Invalid base64url characters or padding present")
    pad = "=" * ((4 - len(seg) % 4) % 4)
    raw = base64.urlsafe_b64decode(seg + pad)
    return json.loads(raw.decode("utf-8"))

def b64url_encode_json(obj: Any) -> str:
    if obj == "":
        return ""
    raw = json.dumps(obj, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")

def audit_acme_bundle(bundle: dict[str, Any], now_iso: str = "2027-01-02T00:00:00Z") -> dict[str, Any]:
    findings: list[dict[str, str]] = []

    def add(rule_id: str, severity: str, title: str, detail: str, remediation: str) -> None:
        findings.append({"rule_id": rule_id, "severity": severity, "title": title, "detail": detail, "remediation": remediation})

    jws = bundle.get("jws") if isinstance(bundle.get("jws"), dict) else {}
    target_url = str(bundle.get("request_url") or "")
    is_post_as_get = bool(bundle.get("post_as_get", False))
    order = bundle.get("order") if isinstance(bundle.get("order"), dict) else {}
    directory = bundle.get("directory") if isinstance(bundle.get("directory"), dict) else {}

    prot_raw = str(jws.get("protected") or "")
    pay_raw = str(jws.get("payload") or "")
    sig_raw = str(jws.get("signature") or "")
    try:
        decoded_prot = b64url_decode_json(prot_raw) if prot_raw else {}
        if not isinstance(decoded_prot, dict):
            prot = {}
            add("ACME-000", "CRITICAL", "Malformed protected header JSON type",
                "Decoded JWS protected header is not a JSON object.",
                "Encode RFC 7515 protected header as a base64url-encoded JSON object.")
        else:
            prot = decoded_prot
    except Exception as exc:
        prot = {}
        add("ACME-000", "CRITICAL", "Malformed base64url protected header", str(exc),
            "Encode RFC 7515 protected header as valid unpadded base64url JSON.")

    if not sig_raw or not B64URL_RE.match(sig_raw):
        add("ACME-010", "CRITICAL", "Missing or malformed JWS signature",
            f"jws.signature={sig_raw!r} is empty or not valid base64url.",
            "Sign the ASCII(BASE64URL(protected) || '.' || BASE64URL(payload)) input and encode as base64url.")

    alg = str(prot.get("alg") or "")
    if alg not in ALLOWED_ALGS:
        add("ACME-001", "CRITICAL", "Forbidden or weak JWS algorithm (RFC 8555 §6.2)",
            f"protected.alg={alg!r} is not an approved asymmetric ACME algorithm.",
            "Use ES256/ES384/EdDSA or RS256/PS256; never use 'none' or HS* MACs.")

    has_jwk = "jwk" in prot and prot["jwk"] is not None
    has_kid = "kid" in prot and bool(prot["kid"])
    eff_url = (target_url or str(prot.get("url") or "")).lower()
    if has_jwk == has_kid:
        add("ACME-002", "HIGH", "Invalid jwk/kid mutual exclusion (RFC 8555 §6.2)",
            f"has_jwk={has_jwk}, has_kid={has_kid}; RFC 8555 requires exactly one of jwk or kid.",
            "Use 'jwk' only for newAccount/revokeCert and 'kid' for all other authenticated requests.")
    elif any(ep in eff_url for ep in JWK_ONLY_ENDPOINTS) and not has_jwk:
        add("ACME-002", "HIGH", "Endpoint requires jwk header (RFC 8555 §6.2)",
            f"Request to {eff_url!r} used kid instead of jwk.",
            "Use 'jwk' when calling newAccount or key-authenticated revokeCert.")

    nonce = str(prot.get("nonce") or "")
    if len(nonce) < 16 or not B64URL_RE.match(nonce):
        add("ACME-003", "HIGH", "Missing or malformed anti-replay nonce (RFC 8555 §6.5.2)",
            f"protected.nonce={nonce!r} is missing, too short, or not valid base64url.",
            "Fetch a fresh Replay-Nonce from the directory newNonce endpoint before signing.")

    prot_url = str(prot.get("url") or "")
    if not prot_url.startswith("https://") or (target_url and prot_url != target_url):
        add("ACME-004", "HIGH", "Protected URL non-HTTPS or mismatched (RFC 8555 §6.4.1)",
            f"protected.url={prot_url!r} vs request_url={target_url!r}.",
            "Bind protected.url to the exact HTTPS endpoint URL being requested.")

    if has_jwk and isinstance(prot.get("jwk"), dict):
        leaked = sorted(set(prot["jwk"].keys()) & PRIVATE_JWK_FIELDS)
        if leaked:
            add("ACME-005", "CRITICAL", "Private key material leaked in JWS jwk header",
                f"Private JWK parameters present in header: {leaked}.",
                "Strip all private key components (d, p, q, dp, dq, qi, k) before embedding jwk.")

    identifiers = order.get("identifiers") or []
    challenges = order.get("challenges") or []
    has_wildcard = any(str(i.get("value", "")).startswith("*.") for i in identifiers if isinstance(i, dict))
    chal_types = {str(c.get("type", "")) for c in challenges if isinstance(c, dict)}
    bad_wild_chals = sorted(chal_types & {"http-01", "tls-alpn-01"})
    if has_wildcard and bad_wild_chals:
        add("ACME-006", "HIGH", "Wildcard identifier paired with forbidden challenge (RFC 8555 §8.3 / RFC 8737)",
            f"Wildcard certificates cannot be validated via {bad_wild_chals}.",
            "Use dns-01 challenge exclusively for wildcard (*.domain) authorizations.")

    exp = order.get("expires")
    if exp:
        try:
            exp_dt = datetime.fromisoformat(str(exp).replace("Z", "+00:00"))
            now_dt = datetime.fromisoformat(now_iso.replace("Z", "+00:00"))
            if exp_dt.tzinfo is None:
                add("ACME-007", "MEDIUM", "Non-RFC-3339 naive order.expires timestamp",
                    f"expires={exp!r} lacks timezone offset (Z or ±HH:MM).",
                    "Use RFC 3339 UTC timestamp with explicit timezone.")
            elif exp_dt < now_dt:
                add("ACME-007", "MEDIUM", "ACME order is expired",
                    f"order.expires={exp} is earlier than reference time {now_iso}.",
                    "Create a fresh ACME order via newOrder before finalizing.")
        except ValueError:
            add("ACME-007", "MEDIUM", "Unparseable order.expires timestamp", f"expires={exp!r}", "Use RFC 3339 UTC timestamp.")

    if is_post_as_get and pay_raw != "":
        add("ACME-008", "HIGH", "POST-as-GET payload must be empty string (RFC 8555 §6.3)",
            f"Received non-empty payload ({len(pay_raw)} chars) on a POST-as-GET resource fetch.",
            "Set JWS payload to empty string '' when performing POST-as-GET.")

    if any(isinstance(v, str) and v.startswith("http://") for v in directory.values()):
        add("ACME-009", "HIGH", "Non-HTTPS endpoint in ACME directory",
            "One or more ACME directory URLs use plaintext http://.",
            "Require https:// for all ACME directory endpoints (RFC 8555 §6.1).")

    weights = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights.get(f["severity"], 5) for f in findings))
    return {"score": score, "decoded_protected": prot, "findings_count": len(findings), "findings": findings}

def _self_test() -> None:
    bad_prot = {
        "alg": "HS256",
        "jwk": {"kty": "EC", "crv": "P-256", "x": "abc", "y": "def", "d": "LEAKED_PRIVATE_KEY"},
        "kid": "https://acme.example/acct/1",
        "nonce": "short!",
        "url": "http://acme.example/order/1",
    }
    bad_bundle = {
        "request_url": "https://acme.example/order/1",
        "post_as_get": True,
        "jws": {
            "protected": b64url_encode_json(bad_prot),
            "payload": b64url_encode_json({"unexpected": True}),
            "signature": "",
        },
        "order": {
            "status": "pending",
            "expires": "2026-01-01T00:00:00Z",
            "identifiers": [{"type": "dns", "value": "*.example.com"}],
            "challenges": [{"type": "tls-alpn-01", "status": "pending"}],
        },
        "directory": {"newNonce": "http://acme.example/new-nonce"},
    }
    r_bad = audit_acme_bundle(bad_bundle)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    expected = {f"ACME-00{i}" for i in range(1, 10)} | {"ACME-010"}
    assert expected == ids, f"Mismatch: {expected ^ ids}"
    assert r_bad["score"] == 0

    # Regression: non-dict jws, padded base64url, naive expires
    r_edge = audit_acme_bundle({"jws": "not-a-dict", "order": {"expires": "2027-01-09T00:00:00"}})
    edge_ids = {f["rule_id"] for f in r_edge["findings"]}
    assert "ACME-007" in edge_ids and "ACME-010" in edge_ids

    good_prot = {
        "alg": "ES256",
        "kid": "https://acme-v02.api.letsencrypt.org/acme/acct/12345",
        "nonce": "0102AbCdEfGhIjKlMnOpQrStUvWxYz",
        "url": "https://acme-v02.api.letsencrypt.org/acme/order/12345/67890",
    }
    good_bundle = {
        "request_url": "https://acme-v02.api.letsencrypt.org/acme/order/12345/67890",
        "post_as_get": True,
        "jws": {"protected": b64url_encode_json(good_prot), "payload": "", "signature": "validSigBase64Url"},
        "order": {
            "status": "ready",
            "expires": "2027-01-09T00:00:00Z",
            "identifiers": [{"type": "dns", "value": "*.example.com"}],
            "challenges": [{"type": "dns-01", "status": "valid"}],
        },
        "directory": {"newNonce": "https://acme-v02.api.letsencrypt.org/acme/new-nonce"},
    }
    r_good = audit_acme_bundle(good_bundle)
    assert r_good["findings_count"] == 0 and r_good["score"] == 100, f"Unexpected: {r_good}"
    print(f"P08 ACME RFC8555 DEBUGGER SELF-TEST PASS (insecure={len(ids)} rules, secure_score={r_good['score']})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="ACME RFC 8555 JWS & Order Security Debugger")
    ap.add_argument("--json", dest="json_path", help="Path to ACME JWS/Order bundle JSON")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.json_path:
        _self_test()
    else:
        data = json.loads(Path(args.json_path).read_text(encoding="utf-8"))
        print(json.dumps(audit_acme_bundle(data), indent=2, ensure_ascii=False))
