#!/usr/bin/env python3
"""Offline RFC 8392 CBOR Web Token (CWT) & COSE (RFC 9052) security debugger."""
from __future__ import annotations

import argparse
import base64
import json
import struct
import sys
import time
from typing import Any, Dict, List, Tuple

# RFC 8392 Section 3.1 Registered CWT Claims
CWT_CLAIMS = {
    1: "iss", 2: "sub", 3: "aud", 4: "exp", 5: "nbf", 6: "iat", 7: "cti", 8: "cnf",
}

# RFC 9052 / IANA COSE Algorithms (selected)
COSE_ALGS = {
    -7: "ES256", -35: "ES384", -36: "ES512", -8: "EdDSA",
    -37: "PS256", -38: "PS384", -39: "PS512",
    5: "HMAC-256/256", 6: "HMAC-384/384", 7: "HMAC-512/512",
    4: "HMAC-256/64",  # truncated 64-bit tag (weak)
    -257: "RS256", -258: "RS384", -259: "RS512",
    -65535: "RS1",     # SHA-1 (deprecated/weak)
    0: "NONE",         # invalid/unassigned
}
WEAK_ALGS = {0, 4, -65535}
STRONG_ALGS = {-7, -35, -36, -8, -37, -38, -39, 5, 6, 7, -257, -258, -259}


class CBORError(ValueError):
    pass


def cbor_encode(obj: Any) -> bytes:
    """Minimal deterministic RFC 8949 CBOR encoder (for tests & tooling)."""
    if isinstance(obj, bool):
        return b"\xf5" if obj else b"\xf4"
    if obj is None:
        return b"\xf6"
    if isinstance(obj, int):
        if obj >= 0:
            return _enc_head(0, obj)
        return _enc_head(1, -1 - obj)
    if isinstance(obj, (bytes, bytearray)):
        return _enc_head(2, len(obj)) + bytes(obj)
    if isinstance(obj, str):
        b = obj.encode("utf-8")
        return _enc_head(3, len(b)) + b
    if isinstance(obj, list):
        return _enc_head(4, len(obj)) + b"".join(cbor_encode(x) for x in obj)
    if isinstance(obj, dict):
        items = list(obj.items())
        return _enc_head(5, len(items)) + b"".join(cbor_encode(k) + cbor_encode(v) for k, v in items)
    if isinstance(obj, tuple) and len(obj) == 2 and obj[0] == "__tag__":
        tag_num, inner = obj[1]
        return _enc_head(6, tag_num) + cbor_encode(inner)
    raise CBORError(f"Unsupported type: {type(obj)}")


def _enc_head(major: int, n: int) -> bytes:
    m = major << 5
    if n < 24:
        return bytes([m | n])
    if n < 0x100:
        return bytes([m | 24, n])
    if n < 0x10000:
        return bytes([m | 25]) + struct.pack(">H", n)
    if n < 0x100000000:
        return bytes([m | 26]) + struct.pack(">I", n)
    return bytes([m | 27]) + struct.pack(">Q", n)


def cbor_decode(data: bytes) -> Any:
    val, pos = _dec_item(data, 0, 0)
    if pos != len(data):
        raise CBORError(f"Trailing bytes after CBOR item ({len(data) - pos} extra bytes)")
    return val


def _dec_uint(data: bytes, pos: int, ai: int) -> Tuple[int, int]:
    if ai < 24:
        return ai, pos
    sizes = {24: (1, "B"), 25: (2, ">H"), 26: (4, ">I"), 27: (8, ">Q")}
    if ai not in sizes:
        raise CBORError(f"Unsupported additional info: {ai}")
    sz, fmt = sizes[ai]
    if pos + sz > len(data):
        raise CBORError("Truncated CBOR integer")
    return struct.unpack(fmt, data[pos:pos + sz])[0], pos + sz


def _dec_item(data: bytes, pos: int, depth: int) -> Tuple[Any, int]:
    if depth > 32:
        raise CBORError("CBOR nesting depth exceeded")
    if pos >= len(data):
        raise CBORError("Unexpected end of CBOR input")
    ib = data[pos]
    pos += 1
    major, ai = ib >> 5, ib & 0x1F
    if major == 0:
        return _dec_uint(data, pos, ai)
    if major == 1:
        n, pos = _dec_uint(data, pos, ai)
        return -1 - n, pos
    if major == 2:
        n, pos = _dec_uint(data, pos, ai)
        if pos + n > len(data):
            raise CBORError("Truncated byte string")
        return data[pos:pos + n], pos + n
    if major == 3:
        n, pos = _dec_uint(data, pos, ai)
        if pos + n > len(data):
            raise CBORError("Truncated text string")
        try:
            return data[pos:pos + n].decode("utf-8"), pos + n
        except UnicodeDecodeError as exc:
            raise CBORError(f"Invalid UTF-8 text string: {exc}") from exc
    if major == 4:
        n, pos = _dec_uint(data, pos, ai)
        arr = []
        for _ in range(n):
            v, pos = _dec_item(data, pos, depth + 1)
            arr.append(v)
        return arr, pos
    if major == 5:
        n, pos = _dec_uint(data, pos, ai)
        mp = {}
        for _ in range(n):
            k, pos = _dec_item(data, pos, depth + 1)
            v, pos = _dec_item(data, pos, depth + 1)
            try:
                dup = k in mp
            except TypeError as exc:
                raise CBORError(f"Unhashable CBOR map key: {type(k).__name__}") from exc
            if dup:
                raise CBORError(f"Duplicate CBOR map key: {k!r}")
            mp[k] = v
        return mp, pos
    if major == 6:
        tag, pos = _dec_uint(data, pos, ai)
        inner, pos = _dec_item(data, pos, depth + 1)
        return ("__tag__", (tag, inner)), pos
    if major == 7:
        if ai == 20:
            return False, pos
        if ai == 21:
            return True, pos
        if ai == 22:
            return None, pos
        if ai == 26:
            if pos + 4 > len(data):
                raise CBORError("Truncated CBOR float32")
            return struct.unpack(">f", data[pos:pos + 4])[0], pos + 4
        if ai == 27:
            if pos + 8 > len(data):
                raise CBORError("Truncated CBOR float64")
            return struct.unpack(">d", data[pos:pos + 8])[0], pos + 8
    raise CBORError(f"Unsupported CBOR major={major} ai={ai}")


def audit_cwt(raw_bytes: bytes, now: int | None = None, max_ttl_days: int = 30) -> Dict[str, Any]:
    now_ts = int(time.time()) if now is None else now
    findings: List[Dict[str, str]] = []

    def add(rid: str, sev: str, msg: str, fix: str) -> None:
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    root = cbor_decode(raw_bytes)
    tags: List[int] = []
    cur = root
    while isinstance(cur, tuple) and cur[0] == "__tag__":
        tags.append(cur[1][0])
        cur = cur[1][1]

    if 61 not in tags:
        add("CWT-001", "LOW", "Missing outer RFC 8392 CWT CBOR tag (61).",
            "Wrap CWT in CBOR tag 61 when explicit typing is required.")

    cose_tag = next((t for t in tags if t in (18, 17, 16, 98, 97, 96)), None)
    if not isinstance(cur, list) or len(cur) != 4:
        add("CWT-002", "CRITICAL", "Decoded structure is not a 4-element COSE_Sign1/COSE_Mac0 array.",
            "Ensure token is a valid RFC 9052 COSE structure.")
        return {"score": 0, "tags": tags, "findings": findings, "claims": {}}

    prot_b, unprot, payload_b, sig_b = cur
    prot = cbor_decode(prot_b) if isinstance(prot_b, bytes) and len(prot_b) > 0 else {}
    unprot = unprot if isinstance(unprot, dict) else {}

    # Algorithm location & strength
    if 1 in unprot and 1 not in prot:
        add("CWT-003", "CRITICAL", "COSE algorithm (header 1) placed in unprotected header map, allowing downgrade tampering.",
            "Move header label 1 (alg) into the protected header bucket.")
    elif 1 in prot and 1 in unprot:
        add("CWT-003", "CRITICAL", f"Duplicate COSE algorithm (header 1) in both protected ({prot[1]}) and unprotected ({unprot[1]}) headers.",
            "Keep header label 1 (alg) exclusively in the protected header bucket.")
    alg = prot.get(1, unprot.get(1))
    if alg is None:
        add("CWT-004", "CRITICAL", "Missing COSE algorithm header (label 1).",
            "Specify a strong IANA COSE algorithm (e.g. ES256=-7 or EdDSA=-8) in protected headers.")
    elif alg in WEAK_ALGS or alg not in STRONG_ALGS:
        add("CWT-004", "CRITICAL", f"Weak, deprecated, or unknown COSE algorithm ({alg}: {COSE_ALGS.get(alg, 'UNKNOWN')}).",
            "Use ES256 (-7), EdDSA (-8), or HMAC-256/256 (5).")

    # Empty signature/tag
    if not isinstance(sig_b, bytes) or len(sig_b) < 16:
        add("CWT-005", "CRITICAL", f"Signature/MAC tag is missing or too short ({len(sig_b) if isinstance(sig_b, bytes) else 0} bytes).",
            "Sign/MAC CWT with a full-length cryptographic tag.")

    # kid injection check
    kid = prot.get(4, unprot.get(4))
    if isinstance(kid, (bytes, str)):
        kid_s = kid.decode("utf-8", errors="ignore") if isinstance(kid, bytes) else kid
        if any(pat in kid_s for pat in ("../", "..\\", "'", ";", "--")):
            add("CWT-006", "HIGH", f"Suspicious path/SQL characters in COSE kid header: '{kid_s}'.",
                "Validate kid strictly against an allowlist of known key IDs.")

    # Decode claims map
    claims_raw = cbor_decode(payload_b) if isinstance(payload_b, bytes) and payload_b else {}
    if not isinstance(claims_raw, dict):
        add("CWT-007", "CRITICAL", "CWT payload is not a CBOR map.",
            "Encode RFC 8392 claims as a CBOR map with integer keys.")
        claims_raw = {}

    named_claims = {CWT_CLAIMS.get(k, str(k)): v for k, v in claims_raw.items()}

    # exp (4)
    exp = claims_raw.get(4)
    if exp is None or isinstance(exp, bool) or not isinstance(exp, (int, float)):
        add("CWT-008", "HIGH", "Missing numeric 'exp' (claim 4) expiration timestamp.",
            "Always set a bounded expiration ('exp') on CWTs.")
    else:
        if exp <= now_ts:
            add("CWT-009", "HIGH", f"Token is expired (exp={exp} <= now={now_ts}).",
                "Reject expired tokens and issue fresh short-lived CWTs.")
        elif exp - now_ts > max_ttl_days * 86400:
            add("CWT-010", "MEDIUM", f"Excessive remaining TTL ({(exp - now_ts) / 86400:.1f} days > {max_ttl_days}d).",
                "Reduce CWT lifetime to limit replay window.")

    # nbf (5) & iat (6)
    nbf = claims_raw.get(5)
    if isinstance(nbf, (int, float)) and not isinstance(nbf, bool) and nbf > now_ts + 300:
        add("CWT-011", "MEDIUM", f"Token not yet valid (nbf={nbf} > now+300s).",
            "Check clock skew and reject premature tokens.")
    iat = claims_raw.get(6)
    if isinstance(iat, (int, float)) and not isinstance(iat, bool) and iat > now_ts + 300:
        add("CWT-012", "MEDIUM", f"Token 'iat' ({iat}) is >5 min in the future.",
            "Verify issuer clock synchronization.")

    # iss (1) & aud (3)
    if 1 not in claims_raw:
        add("CWT-013", "MEDIUM", "Missing 'iss' (claim 1) issuer identifier.",
            "Include 'iss' and pin expected issuer during verification.")
    if 3 not in claims_raw:
        add("CWT-014", "MEDIUM", "Missing 'aud' (claim 3) audience restriction, risking cross-service token replay.",
            "Include explicit 'aud' and verify audience match.")

    weights = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 4}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    counts = {lvl: sum(1 for f in findings if f["severity"] == lvl) for lvl in weights}
    return {
        "score": score, "counts": counts, "tags": tags, "cose_tag": cose_tag,
        "alg": COSE_ALGS.get(alg, str(alg)), "claims": named_claims, "findings": findings,
    }


def run_self_test() -> None:
    now = 1800000000
    # 1. Insecure CWT: alg in unprotected header, RS1 (-65535), empty sig, kid traversal, expired, no iss/aud
    bad_payload = cbor_encode({2: "alice", 4: now - 100, 6: now + 900})
    bad_cwt = cbor_encode(("__tag__", (18, [b"", {1: -65535, 4: b"../../etc/key"}, bad_payload, b"short"])))
    rb = audit_cwt(bad_cwt, now=now)
    ids = {f["id"] for f in rb["findings"]}
    for must in ("CWT-001", "CWT-003", "CWT-004", "CWT-005", "CWT-006", "CWT-009", "CWT-012", "CWT-013", "CWT-014"):
        assert must in ids, f"Missing {must} in {ids}"
    assert rb["score"] == 0

    # 2. Hardened CWT: tag 61 -> tag 18 (COSE_Sign1), protected ES256 (-7), 64-byte sig, iss/sub/aud/exp/iat
    good_prot = cbor_encode({1: -7, 4: b"key-2026-01"})
    good_payload = cbor_encode({1: "https://auth.iot.example", 2: "sensor-42", 3: "telemetry-api", 4: now + 3600, 6: now})
    good_cwt = cbor_encode(("__tag__", (61, ("__tag__", (18, [good_prot, {}, good_payload, b"\xaa" * 64])))))
    rg = audit_cwt(good_cwt, now=now)
    assert rg["score"] == 100 and not rg["findings"], rg
    assert rg["alg"] == "ES256" and rg["claims"]["sub"] == "sensor-42"

    # 3. Adversarial CBOR & claim edge-case regressions (V3)
    for bad_raw in (
        b"\xfa\x00\x00",          # truncated float32
        b"\xfb\x00\x00\x00\x00",  # truncated float64
        b"\x62\xff\xfe",          # invalid UTF-8 text string
        b"\xa1\x80\x01",          # unhashable array map key
        b"\xa2\x01\x02\x01\x03",  # duplicate CBOR map key
    ):
        try:
            cbor_decode(bad_raw)
            raise AssertionError(f"Expected CBORError for {bad_raw!r}")
        except CBORError:
            pass

    bool_exp_cwt = cbor_encode(("__tag__", (61, ("__tag__", (18, [good_prot, {1: -8}, cbor_encode({1: "iss", 3: "aud", 4: True}), b"\xaa" * 64])))))
    r_adv = audit_cwt(bool_exp_cwt, now=now)
    adv_ids = {f["id"] for f in r_adv["findings"]}
    assert "CWT-003" in adv_ids and "CWT-008" in adv_ids, adv_ids
    print(f"SELF-TEST PASS: bad_findings={len(ids)}, good_score={rg['score']}, alg={rg['alg']}, adv_checks=6")


def main() -> int:
    ap = argparse.ArgumentParser(description="RFC 8392 CWT & COSE offline security debugger")
    ap.add_argument("--hex", help="Hex-encoded CWT bytes")
    ap.add_argument("--b64", help="Base64/Base64url-encoded CWT bytes")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    try:
        if args.hex:
            raw = bytes.fromhex(args.hex.strip())
        elif args.b64:
            s = args.b64.strip()
            s += "=" * (-len(s) % 4)
            raw = base64.urlsafe_b64decode(s)
        else:
            ap.error("Provide --hex, --b64, or --self-test")
        rep = audit_cwt(raw)
    except (CBORError, ValueError) as exc:
        print(f"ERROR: Malformed CWT/CBOR input: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(rep, indent=2, default=str, ensure_ascii=False))
    else:
        print(f"CWT Security Score: {rep['score']}/100 | alg={rep['alg']} | counts={rep['counts']}")
        for f in rep["findings"]:
            print(f"  [{f['severity']}] {f['id']}: {f['message']}")
    return 0 if rep["counts"]["CRITICAL"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
