#!/usr/bin/env python3
"""Zero-dependency JWKS (/.well-known/jwks.json) Keyset & Cryptographic Hygiene Auditor (P07).

Audits JSON Web Key Sets against RFC 7517 / RFC 7518 / RFC 8037 / RFC 8725 (JWT Best Current Practices):
exposed private key parameters (d, p, q, dp, dq, qi, k), symmetric 'oct' keys in public JWKS,
weak RSA modulus (< 2048 bits) or small/missing RSA exponent e (< 65537), missing/whitespace/duplicate kid,
case-insensitive unsafe alg, alg/kty/curve mismatches, and EC/OKP curve hygiene.
"""
from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path
from typing import Any

PRIVATE_FIELDS = {"d", "p", "q", "dp", "dq", "qi", "oth", "k"}
UNSAFE_ALGS_LOWER = {"none", "hs256", "hs384", "hs512", "rs1", "rsa1_5"}
SAFE_EC_CURVES = {"P-256", "P-384", "P-521"}
SAFE_OKP_CURVES = {"Ed25519", "Ed448", "X25519", "X448"}
RSA_ALGS = {"RS256", "RS384", "RS512", "PS256", "PS384", "PS512", "RSA-OAEP", "RSA-OAEP-256"}
EC_ALG_TO_CURVE = {"ES256": "P-256", "ES384": "P-384", "ES512": "P-521"}
OKP_ALGS = {"EdDSA"}


def b64url_decode_int(b64s: str) -> int:
    pad = "=" * ((4 - len(b64s) % 4) % 4)
    raw = base64.urlsafe_b64decode(b64s + pad)
    if not raw:
        raise ValueError("empty base64url value")
    return int.from_bytes(raw, "big")


def audit_jwks(doc: Any) -> list[dict]:
    findings: list[dict] = []

    def add(rule: str, sev: str, kid: str, msg: str) -> None:
        findings.append({"rule": rule, "severity": sev, "kid": kid, "message": msg})

    if not isinstance(doc, dict):
        add("JWK-001", "HIGH", "<root>", "JWKS root must be a JSON object containing a 'keys' array.")
        return findings

    keys = doc.get("keys")
    if not isinstance(keys, list) or not keys:
        add("JWK-001", "HIGH", "<root>", "JWKS document missing non-empty 'keys' array.")
        return findings

    seen_kids: set[str] = set()
    for idx, k in enumerate(keys):
        if not isinstance(k, dict):
            add("JWK-001", "MEDIUM", f"<index:{idx}>", "Entry in 'keys' array is not a JSON object.")
            continue
        raw_kid = k.get("kid")
        kid_valid = isinstance(raw_kid, str) and bool(raw_kid.strip())
        kid = raw_kid.strip() if kid_valid else f"<index:{idx}>"
        kty = str(k.get("kty", ""))
        alg = str(k.get("alg", ""))

        # JWK-002: Missing, whitespace-only, or duplicate kid
        if not kid_valid:
            add("JWK-002", "MEDIUM", kid, "Key is missing a non-blank 'kid' (Key ID), impairing zero-downtime key rotation.")
        elif kid in seen_kids:
            add("JWK-002", "HIGH", kid, f"Duplicate 'kid' '{kid}' in JWKS causes ambiguous signature verification.")
        else:
            seen_kids.add(kid)

        # JWK-003: Private key material or symmetric 'oct' key leaked in public JWKS
        leaked = sorted(f for f in PRIVATE_FIELDS if f in k)
        if leaked:
            add("JWK-003", "CRITICAL", kid, f"Private/symmetric key parameter(s) leaked in public JWKS: {', '.join(leaked)}.")
        if kty == "oct":
            add("JWK-003", "CRITICAL", kid, "Symmetric key type 'oct' must never be published in a public JWKS endpoint.")

        # JWK-004: RSA modulus (>= 2048 bits) and public exponent e (>= 65537, odd)
        if kty == "RSA":
            n_val = k.get("n")
            if isinstance(n_val, str) and n_val:
                try:
                    bits = b64url_decode_int(n_val).bit_length()
                    if bits < 2048:
                        add("JWK-004", "HIGH", kid, f"Weak RSA modulus length ({bits} bits); minimum recommended is 2048 bits.")
                except Exception:
                    add("JWK-004", "HIGH", kid, "Malformed base64url RSA modulus 'n'.")
            else:
                add("JWK-004", "HIGH", kid, "RSA key missing modulus 'n'.")

            e_val = k.get("e")
            if isinstance(e_val, str) and e_val:
                try:
                    exp_int = b64url_decode_int(e_val)
                    if exp_int < 65537 or exp_int % 2 == 0:
                        add("JWK-004", "HIGH", kid, f"Weak or invalid RSA public exponent e={exp_int}; require odd e >= 65537 (AQAB).")
                except Exception:
                    add("JWK-004", "HIGH", kid, "Malformed base64url RSA public exponent 'e'.")
            else:
                add("JWK-004", "HIGH", kid, "RSA key missing public exponent 'e'.")

        # JWK-005: EC and OKP curve hygiene
        if kty == "EC":
            crv = str(k.get("crv", ""))
            if crv not in SAFE_EC_CURVES:
                add("JWK-005", "HIGH", kid, f"Unsupported or non-standard EC curve '{crv}'; prefer P-256, P-384, or P-521.")
        elif kty == "OKP":
            crv = str(k.get("crv", ""))
            if crv not in SAFE_OKP_CURVES:
                add("JWK-005", "HIGH", kid, f"Unsupported OKP curve '{crv}'; expected one of {sorted(SAFE_OKP_CURVES)}.")

        # JWK-006: Algorithm hygiene, case-insensitive unsafe check, and alg/kty/curve compatibility
        if alg:
            if alg.lower() in UNSAFE_ALGS_LOWER:
                add("JWK-006", "HIGH", kid, f"Unsafe or symmetric algorithm '{alg}' declared in public JWKS.")
            else:
                if kty == "RSA" and alg not in RSA_ALGS:
                    add("JWK-006", "HIGH", kid, f"Algorithm '{alg}' is incompatible with key type 'RSA'.")
                elif kty == "EC":
                    expected_crv = EC_ALG_TO_CURVE.get(alg)
                    actual_crv = str(k.get("crv", ""))
                    if expected_crv is None:
                        add("JWK-006", "HIGH", kid, f"Algorithm '{alg}' is incompatible with key type 'EC'.")
                    elif actual_crv in SAFE_EC_CURVES and actual_crv != expected_crv:
                        add("JWK-006", "HIGH", kid, f"EC algorithm '{alg}' mismatches curve '{actual_crv}' (expected '{expected_crv}').")
                elif kty == "OKP" and alg not in OKP_ALGS:
                    add("JWK-006", "HIGH", kid, f"Algorithm '{alg}' is incompatible with key type 'OKP' (expected 'EdDSA').")

        if not k.get("use") and not k.get("key_ops"):
            add("JWK-006", "LOW", kid, "Key omits both 'use' and 'key_ops' metadata (explicit 'use: sig' recommended).")

    return findings


def self_test() -> int:
    weak_n = base64.urlsafe_b64encode(b"\x80" + b"\x01" * 127).decode().rstrip("=")
    strong_n = base64.urlsafe_b64encode(b"\x80" + b"\x01" * 255).decode().rstrip("=")
    tiny_e = base64.urlsafe_b64encode(b"\x03").decode().rstrip("=")  # e=3

    assert audit_jwks(["not-an-object"])[0]["rule"] == "JWK-001"

    bad = {
        "keys": [
            {"kty": "RSA", "kid": "   ", "n": weak_n, "e": tiny_e, "d": "SECRET_D", "alg": "hs256"},
            {"kty": "EC", "kid": "k1", "use": "sig", "alg": "ES384", "crv": "P-256", "x": "AA", "y": "BB"},
            {"kty": "OKP", "kid": "k1", "use": "sig", "alg": "RS256", "crv": "BadCurve", "x": "AA"},
        ]
    }
    f_bad = audit_jwks(bad)
    rules = {x["rule"] for x in f_bad}
    assert {"JWK-002", "JWK-003", "JWK-004", "JWK-005", "JWK-006"}.issubset(rules), f"Missing rules: {rules}"
    assert any("e=3" in x["message"] for x in f_bad), "Expected weak RSA exponent e=3 finding"
    assert any("mismatches curve" in x["message"] for x in f_bad), "Expected EC alg/curve mismatch finding"

    good = {
        "keys": [
            {"kty": "RSA", "kid": "rsa-2026-01", "use": "sig", "alg": "RS256", "n": strong_n, "e": "AQAB"},
            {"kty": "EC", "kid": "ec-2026-01", "use": "sig", "alg": "ES256", "crv": "P-256", "x": "AA", "y": "BB"},
            {"kty": "OKP", "kid": "ed-2026-01", "use": "sig", "alg": "EdDSA", "crv": "Ed25519", "x": "AA"},
        ]
    }
    f_good = audit_jwks(good)
    assert len(f_good) == 0, f"Expected 0 findings, got {f_good}"
    print(
        "jwks_audit self-test: 3/3 PASS (non-dict root, whitespace kid, weak e=3, OKP curves, "
        "case-insensitive unsafe alg & alg/kty mismatch caught; clean RSA+EC+OKP JWKS = 0 findings)"
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="JWKS Keyset & Cryptographic Hygiene Auditor")
    ap.add_argument("file", nargs="?", help="Path to jwks.json")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.file:
        ap.error("Provide a jwks.json path or --self-test")
    try:
        doc = json.loads(Path(args.file).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(json.dumps({"findings": [{"rule": "JWK-001", "severity": "HIGH", "kid": "<root>", "message": f"Invalid JSON: {exc}"}], "count": 1}, indent=2))
        return 1
    res = audit_jwks(doc)
    print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    return 1 if any(x["severity"] in ("HIGH", "CRITICAL") for x in res) else 0


if __name__ == "__main__":
    raise SystemExit(main())
