"""Pure-Python RFC 4226 (HOTP) & RFC 6238 (TOTP) OTP engine V2 with strict validation."""

from __future__ import annotations
import base64
import hashlib
import hmac
import struct
import urllib.parse

ALGOS = {
    "SHA1": hashlib.sha1,
    "SHA256": hashlib.sha256,
    "SHA512": hashlib.sha512,
}


def hotp(key: bytes, counter: int, digits: int = 6, algo: str = "SHA1") -> str:
    if not isinstance(key, (bytes, bytearray)) or len(key) == 0:
        raise ValueError("Key must be non-empty bytes.")
    if isinstance(counter, bool) or not isinstance(counter, int) or not (0 <= counter <= 0xFFFFFFFFFFFFFFFF):
        raise ValueError("Counter must be a uint64 integer (0..2^64-1).")
    if isinstance(digits, bool) or not isinstance(digits, int) or not (6 <= digits <= 10):
        raise ValueError("Digits must be an integer between 6 and 10.")
    hash_fn = ALGOS.get(algo.upper())
    if hash_fn is None:
        raise ValueError(f"Unsupported algorithm: {algo}")
    msg = struct.pack(">Q", counter)
    digest = hmac.new(bytes(key), msg, hash_fn).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(code_int % (10 ** digits)).zfill(digits)


def totp(key: bytes, timestamp: int, period: int = 30, t0: int = 0, digits: int = 6, algo: str = "SHA1") -> str:
    if isinstance(period, bool) or not isinstance(period, int) or period <= 0:
        raise ValueError("Period must be a positive integer.")
    if isinstance(t0, bool) or not isinstance(t0, int) or t0 < 0:
        raise ValueError("t0 must be a non-negative integer.")
    if isinstance(timestamp, bool) or not isinstance(timestamp, int) or timestamp < t0:
        raise ValueError("Timestamp must be an integer >= t0.")
    counter = (timestamp - t0) // period
    return hotp(key, counter, digits=digits, algo=algo)


def verify_totp(key: bytes, code: str, timestamp: int, window: int = 1, period: int = 30, t0: int = 0, digits: int = 6, algo: str = "SHA1") -> bool:
    if not isinstance(code, str) or not code.isascii():
        return False
    if isinstance(window, bool) or not isinstance(window, int) or window < 0:
        raise ValueError("Window must be a non-negative integer.")
    if isinstance(period, bool) or not isinstance(period, int) or period <= 0:
        raise ValueError("Period must be a positive integer.")
    if isinstance(t0, bool) or not isinstance(t0, int) or t0 < 0:
        raise ValueError("t0 must be a non-negative integer.")
    if isinstance(timestamp, bool) or not isinstance(timestamp, int) or timestamp < t0:
        raise ValueError("Timestamp must be an integer >= t0.")
    base_counter = (timestamp - t0) // period
    for delta in range(-window, window + 1):
        c = base_counter + delta
        if 0 <= c <= 0xFFFFFFFFFFFFFFFF and hmac.compare_digest(hotp(key, c, digits=digits, algo=algo), code):
            return True
    return False


def build_otpauth_uri(kind: str, label: str, key: bytes, issuer: str = "", digits: int = 6, period: int = 30, algo: str = "SHA1", counter: int = 0) -> str:
    kind_l = kind.lower()
    if kind_l not in ("totp", "hotp"):
        raise ValueError("kind must be 'totp' or 'hotp'.")
    if not isinstance(key, (bytes, bytearray)) or len(key) == 0:
        raise ValueError("Key must be non-empty bytes.")
    if algo.upper() not in ALGOS:
        raise ValueError(f"Unsupported algorithm: {algo}")
    if isinstance(digits, bool) or not isinstance(digits, int) or not (6 <= digits <= 10):
        raise ValueError("Digits must be between 6 and 10.")
    if isinstance(period, bool) or not isinstance(period, int) or period <= 0:
        raise ValueError("Period must be positive.")
    if isinstance(counter, bool) or not isinstance(counter, int) or counter < 0:
        raise ValueError("Counter must be >= 0.")
    secret = base64.b32encode(bytes(key)).decode("ascii").rstrip("=")
    params = {"secret": secret, "algorithm": algo.upper(), "digits": str(digits)}
    if issuer:
        params["issuer"] = issuer
    if kind_l == "totp":
        params["period"] = str(period)
    else:
        params["counter"] = str(counter)
    return f"otpauth://{kind_l}/{urllib.parse.quote(label)}?{urllib.parse.urlencode(params)}"
