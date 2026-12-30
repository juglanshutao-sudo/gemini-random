"""RFC 6455 WebSocket Frame Codec, XOR Masking, and Handshake Accept Calculator."""
import base64, hashlib, struct

GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

def compute_accept_key(sec_websocket_key: str) -> str:
    digest = hashlib.sha1((sec_websocket_key.strip() + GUID).encode("ascii")).digest()
    return base64.b64encode(digest).decode("ascii")

def xor_mask(payload: bytes, mask_key: bytes) -> bytes:
    if len(mask_key) != 4:
        raise ValueError("Masking key must be exactly 4 bytes")
    return bytes(b ^ mask_key[i & 3] for i, b in enumerate(payload))

def encode_frame(payload: bytes, opcode: int = 0x1, fin: bool = True, mask_key: bytes | None = None) -> bytes:
    b0 = (0x80 if fin else 0x00) | (opcode & 0x0F)
    n = len(payload)
    mask_bit = 0x80 if mask_key is not None else 0x00
    if n < 126:
        hdr = bytes([b0, mask_bit | n])
    elif n < 65536:
        hdr = bytes([b0, mask_bit | 126]) + struct.pack("!H", n)
    else:
        hdr = bytes([b0, mask_bit | 127]) + struct.pack("!Q", n)
    if mask_key is not None:
        return hdr + mask_key + xor_mask(payload, mask_key)
    return hdr + payload

def decode_frame(data: bytes) -> tuple[dict, int]:
    if len(data) < 2:
        raise ValueError("Truncated frame header")
    b0, b1 = data[0], data[1]
    fin = bool(b0 & 0x80)
    rsv = (b0 >> 4) & 0x07
    opcode = b0 & 0x0F
    masked = bool(b1 & 0x80)
    length = b1 & 0x7F
    pos = 2
    if length == 126:
        if len(data) < pos + 2: raise ValueError("Truncated 16-bit length")
        length = struct.unpack("!H", data[pos:pos + 2])[0]; pos += 2
    elif length == 127:
        if len(data) < pos + 8: raise ValueError("Truncated 64-bit length")
        length = struct.unpack("!Q", data[pos:pos + 8])[0]; pos += 8
    mask_key = None
    if masked:
        if len(data) < pos + 4: raise ValueError("Truncated mask key")
        mask_key = data[pos:pos + 4]; pos += 4
    if len(data) < pos + length:
        raise ValueError("Truncated payload")
    payload = data[pos:pos + length]
    if masked and mask_key is not None:
        payload = xor_mask(payload, mask_key)
    return {"fin": fin, "rsv": rsv, "opcode": opcode, "masked": masked, "payload": payload}, pos + length
