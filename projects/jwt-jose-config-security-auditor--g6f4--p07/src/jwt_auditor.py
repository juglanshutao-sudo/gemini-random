"""Offline JWT / JWKS / JOSE security auditor CLI (V2 hardened)."""

from __future__ import annotations
import argparse
import base64
import json
import re
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path

KID_INJECTION_RE = re.compile(r"(\.\./|\.\.\\|%2e%2e|['\";]|--|/\*|\$\(|`|\$\{|\||&|\x00|\r|\n)", re.IGNORECASE)


@dataclass
class Finding:
    rule_id: str
    severity: str
    target: str
    message: str


def _b64url_decode(segment: str) -> bytes:
    if not re.fullmatch(r"[A-Za-z0-9_-]*={0,2}", segment):
        raise ValueError("Invalid base64url characters")
    pad = "=" * ((4 - len(segment) % 4) % 4)
    return base64.urlsafe_b64decode(segment + pad)


def _is_num(val) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def audit_jwt_token(token: str, max_ttl_seconds: int = 86400) -> list[Finding]:
    findings: list[Finding] = []
    parts = token.strip().split(".")
    if len(parts) != 3:
        return [Finding("JWT000", "HIGH", "token", f"Malformed JWS compact token (expected 3 segments, got {len(parts)}).")]
    try:
        header = json.loads(_b64url_decode(parts[0]).decode("utf-8"))
        payload = json.loads(_b64url_decode(parts[1]).decode("utf-8"))
    except Exception as exc:
        return [Finding("JWT000", "HIGH", "token", f"Failed to decode JWT header/payload JSON: {exc}")]
    if not isinstance(header, dict) or not isinstance(payload, dict):
        return [Finding("JWT000", "HIGH", "token", "JWT header and payload must be JSON objects.")]

    alg = str(header.get("alg", "")).strip()
    if not alg or alg.lower() == "none":
        findings.append(Finding("JWT001", "HIGH", "header.alg", f"Insecure JWT algorithm '{alg or '<missing>'}' allows unsigned forgery."))
    if not parts[2]:
        findings.append(Finding("JWT002", "HIGH", "signature", "Empty JWT signature segment."))

    for hdr in ("jku", "x5u", "jwk", "x5c"):
        if hdr in header:
            findings.append(Finding("JWT003", "HIGH", f"header.{hdr}", f"Untrusted key/cert-injection header '{hdr}' embedded in JWT."))

    kid = header.get("kid")
    if kid is not None:
        if not isinstance(kid, str):
            findings.append(Finding("JWT004", "HIGH", "header.kid", f"Non-string 'kid' header type: {type(kid).__name__}."))
        elif KID_INJECTION_RE.search(kid):
            findings.append(Finding("JWT004", "HIGH", "header.kid", f"Suspicious injection pattern in kid '{kid}'."))

    exp = payload.get("exp")
    iat = payload.get("iat")
    if exp is None:
        findings.append(Finding("JWT005", "HIGH", "payload.exp", "Missing 'exp' expiration claim; token never expires."))
    elif not _is_num(exp):
        findings.append(Finding("JWT005", "HIGH", "payload.exp", f"Invalid non-numeric 'exp' claim: {exp!r}."))
    else:
        base_t = iat if _is_num(iat) else time.time()
        if (exp - base_t) > max_ttl_seconds:
            findings.append(Finding("JWT006", "MEDIUM", "payload.exp", f"Token lifetime ({int(exp - base_t)}s) exceeds max recommended TTL ({max_ttl_seconds}s)."))

    for req_claim in ("iss", "aud"):
        val = payload.get(req_claim)
        if not val or (isinstance(val, str) and not val.strip()):
            findings.append(Finding("JWT007", "MEDIUM", f"payload.{req_claim}", f"Missing or blank '{req_claim}' claim."))
    return findings


def audit_jwks(jwks: dict) -> list[Finding]:
    if not isinstance(jwks, dict):
        return [Finding("JWK000", "HIGH", "jwks", "JWKS root must be a JSON object.")]
    findings: list[Finding] = []
    keys = jwks.get("keys")
    if not isinstance(keys, list) or not keys:
        return [Finding("JWK000", "HIGH", "jwks.keys", "JWKS contains no 'keys' array.")]
    seen_kids: set[str] = set()
    for idx, k in enumerate(keys):
        if not isinstance(k, dict):
            continue
        kty = str(k.get("kty", ""))
        kid = k.get("kid")
        if not isinstance(kid, str) or not kid.strip():
            findings.append(Finding("JWK001", "MEDIUM", f"keys[{idx}]", "JWK missing valid string 'kid' identifier."))
        elif kid in seen_kids:
            findings.append(Finding("JWK002", "HIGH", f"keys[{idx}]", f"Duplicate 'kid' '{kid}' in JWKS."))
        else:
            seen_kids.add(kid)

        if kty == "oct":
            findings.append(Finding("JWK003", "HIGH", f"keys[{idx}]", "Symmetric 'oct' secret key published inside JWKS!"))
        elif kty in ("EC", "OKP"):
            if "d" in k:
                findings.append(Finding("JWK004", "HIGH", f"keys[{idx}]", f"{kty} private key parameter ('d') leaked in JWKS!"))
        elif kty == "RSA":
            if any(p in k for p in ("d", "p", "q", "dp", "dq", "qi", "oth")):
                findings.append(Finding("JWK004", "HIGH", f"keys[{idx}]", "RSA private/CRT key material leaked in JWKS!"))
            n_val = k.get("n")
            if isinstance(n_val, str):
                try:
                    raw = _b64url_decode(n_val)
                    bits = int.from_bytes(raw, "big").bit_length()
                    if bits < 2048:
                        findings.append(Finding("JWK005", "HIGH", f"keys[{idx}]", f"Weak RSA modulus length ({bits} bits < 2048)."))
                except Exception:
                    findings.append(Finding("JWK005", "HIGH", f"keys[{idx}]", "Malformed base64url RSA modulus 'n'."))
    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit JWT tokens or JWKS key sets for security hazards.")
    ap.add_argument("--token", help="Compact JWT string")
    ap.add_argument("--jwks", help="Path to JWKS JSON file")
    ap.add_argument("--json", action="store_true", dest="as_json")
    args = ap.parse_args(argv)
    findings: list[Finding] = []
    if args.token:
        findings.extend(audit_jwt_token(args.token))
    if args.jwks:
        findings.extend(audit_jwks(json.loads(Path(args.jwks).read_text(encoding="utf-8"))))
    if args.as_json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.target}): {f.message}")
    return 1 if any(f.severity == "HIGH" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
