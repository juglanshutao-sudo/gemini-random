from .ubjson import encode, decode


def main():
    sample = {
        "name": "gemini-random",
        "ok": True,
        "count": 42000,
        "ratio": 3.1415926,
        "blob": b"\x01\x02\x03\xfe\xff",
        "big": 10**30,
        "tags": ["ubjson", "draft12", None],
    }
    raw = encode(sample)
    restored = decode(raw)
    print({"encoded_bytes": len(raw), "roundtrip_ok": restored == sample})


if __name__ == "__main__":
    main()
