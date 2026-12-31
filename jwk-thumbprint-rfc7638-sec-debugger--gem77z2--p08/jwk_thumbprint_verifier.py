#!/usr/bin/env python3
"""RFC 7638 JWK Thumbprint & Key Security Verifier (Batch 77 P08)."""
import base64
import hashlib
import json
import sys
from pathlib import Path

REQUIRED_BY_KTY = {
    "RSA": ("e", "kty", "n"),
    "EC": ("crv", "kty", "x", "y"),
    "OKP": ("crv", "kty", "x"),
    "oct": ("k", "kty"),
}
PRIVATE_MEMBERS = {"d", "p", "q", "dp", "dq", "qi", "oth", "k"}

def b64url_decode(s: str) -> bytes:
    if not isinstance(s, str) or "=" in s or len(s) % 4 == 1:
        raise ValueError("Invalid unpadded base64url string")
    std = s.replace("-", "+").replace("_", "/")
    pad = "=" * ((4 - len(std) % 4) % 4)
    return base64.b64decode(std + pad, validate=True)

def canonical_jwk_json(jwk: dict) -> str:
    kty = jwk.get("kty")
    if kty not in REQUIRED_BY_KTY:
        raise ValueError(f"Unsupported or missing kty: {kty}")
    req = REQUIRED_BY_KTY[kty]
    for m in req:
        if m not in jwk or not isinstance(jwk[m], str) or not jwk[m]:
            raise ValueError(f"Missing required RFC 7638 member '{m}' for kty={kty}")
    ordered = {m: jwk[m] for m in sorted(req)}
    return json.dumps(ordered, separators=(",", ":"), ensure_ascii=False)

def jwk_thumbprint(jwk: dict, alg: str = "sha256") -> str:
    canon = canonical_jwk_json(jwk).encode("utf-8")
    digest = hashlib.new(alg, canon).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")

def audit_jwk(jwk: dict) -> dict:
    findings = []
    kty = jwk.get("kty", "")
    priv = sorted(m for m in PRIVATE_MEMBERS if m in jwk)
    if priv:
        findings.append({"id": "JWK-01", "severity": "CRITICAL", "title": "Private or symmetric secret material present",
                         "detail": f"Contains sensitive member(s): {', '.join(priv)}. Never publish in public JWKS."})
    if jwk.get("alg", "").lower() == "none":
        findings.append({"id": "JWK-02", "severity": "CRITICAL", "title": "alg='none' forbidden",
                         "detail": "Algorithm 'none' disables cryptographic verification."})
    if kty == "RSA" and isinstance(jwk.get("n"), str):
        try:
            bits = int.from_bytes(b64url_decode(jwk["n"]), "big").bit_length()
            if bits < 2048:
                findings.append({"id": "JWK-03", "severity": "HIGH", "title": f"Weak RSA modulus ({bits} bits)",
                                 "detail": "NIST SP 800-57 requires >=2048-bit RSA keys."})
        except Exception:
            findings.append({"id": "JWK-04", "severity": "HIGH", "title": "Invalid base64url RSA modulus n", "detail": "Cannot decode n."})
    if "use" in jwk and "key_ops" in jwk:
        findings.append({"id": "JWK-05", "severity": "MEDIUM", "title": "Both 'use' and 'key_ops' specified",
                         "detail": "RFC 7517 Section 4.3 warns against combining 'use' and 'key_ops' unless strictly consistent."})
    if not isinstance(jwk.get("kid"), str) or not jwk.get("kid").strip():
        findings.append({"id": "JWK-06", "severity": "LOW", "title": "Missing 'kid' key identifier",
                         "detail": "Setting 'kid' to the RFC 7638 SHA-256 thumbprint simplifies key rotation."})
    tp256 = jwk_thumbprint(jwk, "sha256")
    return {"kty": kty, "canonical": canonical_jwk_json(jwk), "thumbprint_sha256": tp256, "findings": findings}

def self_test():
    # Official RFC 7638 Section 3.1 RSA test vector
    rfc_vec = {
        "kty": "RSA",
        "n": "0vx7agoebGcQSuuPiLJXZptN9nndrQmbXEps2aiAFbWhM78LhWx4cbbfAAtVT86zwu1RK7aPFFxuhDR1L6tSoc_BJECPebWKRXjBZCiFV4n3oknjhMstn64tZ_2W-5JsGY4Hc5n9yBXArwl93lqt7_RN5w6Cf0h4QyQ5v-65YGjQR0_FDW2QvzqY368QQMicAtaSqzs8KJZgnYb9c7d0zgdAZHzu6qMQvRL5hajrn1n91CbOpbISD08qNLyrdkt-bFTWhAI4vMQFh6WeZu0fM4lFd2NcRwr3XPksINHaQ-G_xBniIqbw0Ls1jF44-csFCur-kEgU8awapJzKnqDKgw",
        "e": "AQAB",
        "alg": "RS256",
        "kid": "2011-04-29",
    }
    res = audit_jwk(rfc_vec)
    expected = "NzbLsXh8uDCcd-6MNwXF4W_7noWXFZAfHkxZsRGC9Xs"
    assert res["thumbprint_sha256"] == expected, f"Got {res['thumbprint_sha256']} != {expected}"
    assert len(res["findings"]) == 0, res["findings"]

    # Private leak + weak alg test
    bad = {"kty": "EC", "crv": "P-256", "x": "f83OJ3D2xF1Bg8vub9tLe1gHMzV76e8Tus9uPHvRVEU", "y": "x_FEzRu9m36HLN_tue659LNpXW6pCyStikYjKIWI5a0", "d": "jpsQnnGQmL-YBIffH1136cspYG6-0iY7X1fCE9-E9LI", "alg": "none"}
    r_bad = audit_jwk(bad)
    assert any(f["id"] == "JWK-01" for f in r_bad["findings"])
    assert any(f["id"] == "JWK-02" for f in r_bad["findings"])
    print(f"P08 JWK RFC7638 SELF-TEST PASS: rfc7638_vec={res['thumbprint_sha256']} bad_findings={len(r_bad['findings'])}")

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    elif len(sys.argv) > 1:
        data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
        print(json.dumps(audit_jwk(data), indent=2))
    else:
        self_test()
