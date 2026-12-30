#!/usr/bin/env python3
"""Offline X.509 PEM Certificate & ASN.1 DER Hygiene Auditor CLI (P05, V3).

Zero-dependency pure-Python ASN.1 DER/PEM parser auditing X.509 certificates for:
- X509-001: Expired certificate or expiring within --warn-days (default 30)
- X509-002: Weak signature algorithm (MD5 / SHA-1) or inner/outer signature mismatch
- X509-003: Weak public key (RSA < 2048 bits using exact bit_length(), or weak EC curve)
- X509-004: Missing Subject Alternative Name (SAN) extension on leaf certificate
- X509-005: Self-signed leaf certificate (Issuer == Subject and not CA)
- X509-006: Excessively long validity window (> 398 days per CA/B Forum Baseline)
- X509-007: Non-critical basicConstraints on CA certificate (RFC 5280 §4.2.1.9)
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import re
from pathlib import Path

PEM_RE = re.compile(r"-----BEGIN CERTIFICATE-----\s*([A-Za-z0-9+/=\s]+?)\s*-----END CERTIFICATE-----")
UTC_TIME_RE = re.compile(r"^(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})(Z|[+-]\d{4})$")
GEN_TIME_RE = re.compile(r"^(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})(?:\.\d+)?(Z|[+-]\d{4})$")

OID_NAMES = {
    "1.2.840.113549.1.1.4": "md5WithRSAEncryption",
    "1.2.840.113549.1.1.5": "sha1WithRSAEncryption",
    "1.2.840.113549.1.1.10": "rsassaPss",
    "1.2.840.113549.1.1.11": "sha256WithRSAEncryption",
    "1.2.840.113549.1.1.12": "sha384WithRSAEncryption",
    "1.2.840.113549.1.1.13": "sha512WithRSAEncryption",
    "1.2.840.10045.4.1": "ecdsa-with-SHA1",
    "1.2.840.10045.4.3.2": "ecdsa-with-SHA256",
    "1.2.840.10045.4.3.3": "ecdsa-with-SHA384",
    "1.2.840.10045.4.3.4": "ecdsa-with-SHA512",
    "1.2.840.113549.1.1.1": "rsaEncryption",
    "1.2.840.10045.2.1": "id-ecPublicKey",
    "1.2.840.10045.3.1.1": "secp192r1",
    "1.2.840.10045.3.1.7": "secp256r1",
    "1.3.132.0.34": "secp384r1",
    "1.3.132.0.35": "secp521r1",
    "1.3.101.112": "Ed25519",
    "1.3.101.113": "Ed448",
    "2.5.29.17": "subjectAltName",
    "2.5.29.19": "basicConstraints",
}
WEAK_SIG_OIDS = {"1.2.840.113549.1.1.4", "1.2.840.113549.1.1.5", "1.2.840.10045.4.1"}
APPROVED_EC_CURVES = {"1.2.840.10045.3.1.7", "1.3.132.0.34", "1.3.132.0.35"}


def parse_tlv(data: bytes, offset: int = 0) -> tuple[int, bytes, int]:
    if offset >= len(data):
        raise ValueError("Truncated DER data")
    tag = data[offset]
    offset += 1
    if offset >= len(data):
        raise ValueError("Truncated DER length")
    first = data[offset]
    offset += 1
    if first < 0x80:
        length = first
    else:
        nbytes = first & 0x7F
        if nbytes == 0 or offset + nbytes > len(data):
            raise ValueError("Unsupported indefinite or truncated DER length")
        raw_len = data[offset : offset + nbytes]
        if raw_len[0] == 0:
            raise ValueError("Non-minimal DER length encoding")
        length = int.from_bytes(raw_len, "big")
        if length < 0x80:
            raise ValueError("Non-minimal long-form DER length")
        offset += nbytes
    end = offset + length
    if end > len(data):
        raise ValueError("DER value exceeds buffer")
    return tag, data[offset:end], end


def parse_children(val: bytes) -> list[tuple[int, bytes]]:
    out = []
    pos = 0
    while pos < len(val):
        t, v, pos = parse_tlv(val, pos)
        out.append((t, v))
    return out


def decode_oid(b: bytes) -> str:
    if not b:
        return ""
    # Fix arc 2.x: first byte >= 80 means arc0 = 2, arc1 = b[0] - 80
    if b[0] >= 80:
        arcs = [2, b[0] - 80]
    else:
        arcs = [b[0] // 40, b[0] % 40]
    val = 0
    in_arc = False
    for byte in b[1:]:
        val = (val << 7) | (byte & 0x7F)
        in_arc = True
        if not (byte & 0x80):
            arcs.append(val)
            val = 0
            in_arc = False
    if in_arc:
        raise ValueError("Truncated base-128 OID arc")
    return ".".join(str(x) for x in arcs)


def _tz_from_str(tzs: str) -> dt.timezone:
    if tzs == "Z":
        return dt.timezone.utc
    sign = 1 if tzs[0] == "+" else -1
    hh, mm = int(tzs[1:3]), int(tzs[3:5])
    return dt.timezone(dt.timedelta(minutes=sign * (hh * 60 + mm)))


def decode_time(tag: int, b: bytes) -> dt.datetime:
    s = b.decode("ascii")
    if tag == 0x17:
        m = UTC_TIME_RE.match(s)
        if not m:
            raise ValueError(f"Malformed UTCTime: {s!r}")
        yy = int(m.group(1))
        year = 2000 + yy if yy < 50 else 1900 + yy
        return dt.datetime(year, int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5)), int(m.group(6)), tzinfo=_tz_from_str(m.group(7))).astimezone(dt.timezone.utc)
    if tag == 0x18:
        m = GEN_TIME_RE.match(s)
        if not m:
            raise ValueError(f"Malformed GeneralizedTime: {s!r}")
        return dt.datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5)), int(m.group(6)), tzinfo=_tz_from_str(m.group(7))).astimezone(dt.timezone.utc)
    raise ValueError(f"Unsupported ASN.1 time tag: {hex(tag)}")


def audit_der(der: bytes, now: dt.datetime | None = None, warn_days: int = 30) -> dict:
    now = now or dt.datetime.now(dt.timezone.utc)
    findings: list[dict] = []
    top_tag, cert_val, top_end = parse_tlv(der, 0)
    if top_tag != 0x30 or top_end != len(der):
        raise ValueError("Invalid top-level X.509 SEQUENCE or trailing bytes")
    cert_parts = parse_children(cert_val)
    tbs_val = cert_parts[0][1]
    sig_alg_parts = parse_children(cert_parts[1][1])
    sig_oid = decode_oid(sig_alg_parts[0][1])
    sig_name = OID_NAMES.get(sig_oid, sig_oid)

    tbs = parse_children(tbs_val)
    idx = 1 if tbs[0][0] == 0xA0 else 0
    tbs_sig_oid = decode_oid(parse_children(tbs[idx + 1][1])[0][1])
    if tbs_sig_oid != sig_oid:
        findings.append({"rule": "X509-002", "severity": "CRITICAL", "message": f"TBS signature OID ({tbs_sig_oid}) mismatches outer signature OID ({sig_oid})"})

    issuer_raw = tbs[idx + 2][1]
    validity_parts = parse_children(tbs[idx + 3][1])
    not_before = decode_time(validity_parts[0][0], validity_parts[0][1])
    not_after = decode_time(validity_parts[1][0], validity_parts[1][1])
    subject_raw = tbs[idx + 4][1]
    spki_parts = parse_children(tbs[idx + 5][1])
    spki_alg_parts = parse_children(spki_parts[0][1])
    pk_alg_oid = decode_oid(spki_alg_parts[0][1])

    pk_bits = None
    ec_curve = None
    if pk_alg_oid == "1.2.840.113549.1.1.1":  # RSA
        bitstr = spki_parts[1][1][1:]
        rsa_seq = parse_children(parse_tlv(bitstr, 0)[1])
        modulus = rsa_seq[0][1].lstrip(b"\x00")
        pk_bits = int.from_bytes(modulus, "big").bit_length()
    elif pk_alg_oid == "1.2.840.10045.2.1" and len(spki_alg_parts) >= 2 and spki_alg_parts[1][0] == 0x06:
        ec_curve = decode_oid(spki_alg_parts[1][1])
        if ec_curve not in APPROVED_EC_CURVES:
            findings.append({"rule": "X509-003", "severity": "CRITICAL", "message": f"Unapproved or weak EC curve: {OID_NAMES.get(ec_curve, ec_curve)}"})

    has_san = False
    is_ca = False
    bc_critical = False
    for tag, val in tbs[idx + 6 :]:
        if tag == 0xA3:
            exts_seq = parse_children(parse_tlv(val, 0)[1])
            for _, ext_val in exts_seq:
                ep = parse_children(ext_val)
                if len(ep) not in (2, 3) or ep[-1][0] != 0x04:
                    continue
                is_crit = len(ep) == 3 and ep[1][0] == 0x01 and ep[1][1] != b"\x00"
                eoid = decode_oid(ep[0][1])
                if eoid == "2.5.29.17":
                    has_san = True
                elif eoid == "2.5.29.19":
                    bc_parts = parse_children(parse_tlv(ep[-1][1], 0)[1])
                    if bc_parts and bc_parts[0][0] == 0x01 and bc_parts[0][1] != b"\x00":
                        is_ca = True
                        bc_critical = is_crit

    if is_ca and not bc_critical:
        findings.append({"rule": "X509-007", "severity": "MEDIUM", "message": "CA certificate basicConstraints extension is not marked critical"})

    if now > not_after:
        findings.append({"rule": "X509-001", "severity": "CRITICAL", "message": f"Certificate expired on {not_after.isoformat()}"})
    elif (not_after - now).days <= warn_days:
        findings.append({"rule": "X509-001", "severity": "HIGH", "message": f"Certificate expires within {(not_after - now).days} days ({not_after.isoformat()})"})

    if sig_oid in WEAK_SIG_OIDS:
        findings.append({"rule": "X509-002", "severity": "CRITICAL", "message": f"Weak signature algorithm: {sig_name}"})

    if pk_bits is not None and pk_bits < 2048:
        findings.append({"rule": "X509-003", "severity": "CRITICAL", "message": f"Weak RSA key size: {pk_bits} bits (< 2048)"})

    if not is_ca and not has_san:
        findings.append({"rule": "X509-004", "severity": "HIGH", "message": "Leaf certificate missing Subject Alternative Name (SAN) extension"})

    if not is_ca and issuer_raw == subject_raw:
        findings.append({"rule": "X509-005", "severity": "MEDIUM", "message": "Self-signed leaf certificate (Issuer == Subject, CA=false)"})

    lifespan_days = (not_after - not_before).days
    if not is_ca and lifespan_days > 398:
        findings.append({"rule": "X509-006", "severity": "MEDIUM", "message": f"Leaf validity lifespan {lifespan_days} days exceeds CA/B Forum 398-day limit"})

    return {
        "signature_algorithm": sig_name,
        "public_key_algorithm": OID_NAMES.get(pk_alg_oid, pk_alg_oid),
        "rsa_bits": pk_bits,
        "ec_curve": OID_NAMES.get(ec_curve, ec_curve) if ec_curve else None,
        "is_ca": is_ca,
        "has_san": has_san,
        "not_before": not_before.isoformat(),
        "not_after": not_after.isoformat(),
        "findings": findings,
    }


def _der_len(n: int) -> bytes:
    if n < 0x80:
        return bytes([n])
    b = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([0x80 | len(b)]) + b


def _tlv(tag: int, body: bytes) -> bytes:
    return bytes([tag]) + _der_len(len(body)) + body


def _enc_oid(oid: str) -> bytes:
    parts = [int(x) for x in oid.split(".")]
    out = bytearray([parts[0] * 40 + parts[1]])
    for p in parts[2:]:
        buf = [p & 0x7F]
        p >>= 7
        while p:
            buf.append(0x80 | (p & 0x7F))
            p >>= 7
        out.extend(reversed(buf))
    return _tlv(0x06, bytes(out))


def _build_synthetic_der(sig_oid: str, rsa_bits: int, not_after_utc: str, include_san: bool, self_signed: bool = True) -> bytes:
    ver = _tlv(0xA0, _tlv(0x02, b"\x02"))
    serial = _tlv(0x02, b"\x01")
    alg = _tlv(0x30, _enc_oid(sig_oid) + _tlv(0x05, b""))
    issuer = _tlv(0x30, _tlv(0x31, _tlv(0x30, _enc_oid("2.5.4.3") + _tlv(0x0C, b"issuer.local"))))
    subj = issuer if self_signed else _tlv(0x30, _tlv(0x31, _tlv(0x30, _enc_oid("2.5.4.3") + _tlv(0x0C, b"leaf.local"))))
    val = _tlv(0x30, _tlv(0x17, b"260101000000Z") + _tlv(0x17, not_after_utc.encode("ascii")))
    mod_int = (1 << (rsa_bits - 1)) | 1
    mod_bytes = mod_int.to_bytes((mod_int.bit_length() + 7) // 8, "big")
    if mod_bytes[0] & 0x80:
        mod_bytes = b"\x00" + mod_bytes
    rsa_pub = _tlv(0x30, _tlv(0x02, mod_bytes) + _tlv(0x02, b"\x01\x00\x01"))
    spki = _tlv(0x30, _tlv(0x30, _enc_oid("1.2.840.113549.1.1.1") + _tlv(0x05, b"")) + _tlv(0x03, b"\x00" + rsa_pub))
    exts = []
    if include_san:
        exts.append(_tlv(0x30, _enc_oid("2.5.29.17") + _tlv(0x04, _tlv(0x30, _tlv(0x82, b"example.com")))))
    ext_block = _tlv(0xA3, _tlv(0x30, b"".join(exts))) if exts else b""
    tbs = _tlv(0x30, ver + serial + alg + issuer + val + subj + spki + ext_block)
    return _tlv(0x30, tbs + alg + _tlv(0x03, b"\x00\xde\xad\xbe\xef"))


def self_test() -> int:
    ref_now = dt.datetime(2026, 6, 1, tzinfo=dt.timezone.utc)
    # 2047-bit RSA must be caught by exact bit_length()!
    bad = _build_synthetic_der("1.2.840.113549.1.1.5", 2047, "250101000000Z", include_san=False, self_signed=True)
    res_bad = audit_der(bad, now=ref_now)
    rules_bad = {f["rule"] for f in res_bad["findings"]}
    assert res_bad["rsa_bits"] == 2047
    assert {"X509-001", "X509-002", "X509-003", "X509-004", "X509-005"} <= rules_bad, f"Missing rules: {rules_bad}"

    good = _build_synthetic_der("1.2.840.113549.1.1.11", 2048, "261201000000Z", include_san=True, self_signed=False)
    res_good = audit_der(good, now=ref_now)
    assert res_good["rsa_bits"] == 2048 and res_good["findings"] == [], f"Unexpected findings: {res_good['findings']}"
    print("cert_audit self-test: 2/2 PASS (exact 2047-bit RSA caught; clean 2048-bit SHA-256 SAN cert = 0 findings)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline X.509 PEM Certificate Hygiene Auditor")
    ap.add_argument("pem_file", nargs="?", help="Path to PEM certificate or bundle")
    ap.add_argument("--warn-days", type=int, default=30)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.pem_file:
        ap.error("Provide pem_file or --self-test")
    text = Path(args.pem_file).read_text(encoding="utf-8")
    certs = [audit_der(base64.b64decode(re.sub(r"\s+", "", m.group(1)), validate=True), warn_days=args.warn_days) for m in PEM_RE.finditer(text)]
    print(json.dumps({"certificate_count": len(certs), "certificates": certs}, indent=2))
    return 1 if any(c["findings"] for c in certs) else 0


if __name__ == "__main__":
    raise SystemExit(main())
