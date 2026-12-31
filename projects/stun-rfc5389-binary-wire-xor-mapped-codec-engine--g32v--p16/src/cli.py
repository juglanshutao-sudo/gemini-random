import json
from .stun_codec import (
    BINDING_RESPONSE, ATTR_XOR_MAPPED_ADDRESS, ATTR_SOFTWARE,
    StunMessage, StunAttribute, encode_xor_mapped_address,
    encode_message, decode_message, decode_xor_mapped_address,
)


def main():
    tx = bytes.fromhex("b7e7a701bc34d686fa87dfae")
    msg = StunMessage(BINDING_RESPONSE, tx, [
        StunAttribute(ATTR_SOFTWARE, b"gemini-stun/1.0"),
        StunAttribute(ATTR_XOR_MAPPED_ADDRESS, encode_xor_mapped_address("192.0.2.1", 32853, tx)),
    ])
    wire = encode_message(msg, integrity_key=b"test-secret-key", add_fingerprint=True)
    dec, checks = decode_message(wire, integrity_key=b"test-secret-key")
    ip, port = decode_xor_mapped_address(dec.attributes[1].value, tx)
    print(json.dumps({"wire_bytes": len(wire), "ip": ip, "port": port, "checks": checks}, indent=2))


if __name__ == "__main__":
    main()
