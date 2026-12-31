import json
from .ubjson import encode, decode


def main():
    sample = {"name": "ubjson-v1", "ok": True, "ints": [10, 20, 30, 40, 50], "raw": b"\\x01\\x02\\x03"}
    wire = encode(sample)
    restored = decode(wire)
    print(json.dumps({"wire_bytes": len(wire), "roundtrip_ok": restored == sample}, indent=2))


if __name__ == "__main__":
    main()
