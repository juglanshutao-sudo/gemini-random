"""RFC 6455 WebSocket Frame Codec V2 with Strict §5.2/§5.5/§7.4 Validation & Handshake."""
import base64, hashlib, os, struct

WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
VALID_OPCODES = {0x0, 0x1, 0x2, 0x8, 0x9, 0xA}
FORBIDDEN_CLOSE_CODES = {1004, 1005, 1006, 1015}

def compute_accept_key(sec_websocket_key: str) -> str:
    digest = hashlib.sha1((sec_websocket_key.strip() + WS_GUID).encode("ascii")).digest()
    return base64.b64encode(digest).decode("ascii")

def xor_mask(payload: bytes, mask_key: bytes) -> bytes:
    if len(mask_key) != 4:
        raise ValueError("Masking key must be exactly 4 bytes")
    return bytes(b ^ mask_key[i & 3] for i, b in enumerate(payload))

def validate_close_payload(payload: bytes) -> tuple[int | None, str]:
    if len(payload) == 0:
        return None, ""
    if len(payload) == 1:
        raise ValueError("Close frame payload cannot be 1 byte (RFC 6455 §5.5.1)")
    code = struct.unpack("!H", payload[:2])[0]
    if code < 1000 or code >= 5000 or code in FORBIDDEN_CLOSE_CODES or (1016 <= code <= 2999):
        raise ValueError(f"Invalid WebSocket Close status code: {code}")
    try:
        reason = payload[2:].decode("utf-8")
    except UnicodeDecodeError as e:
        raise ValueError("Close reason must be valid UTF-8") from e
    return code, reason

def encode_frame(payload: bytes, opcode: int = 0x1, fin: bool = True, masked: bool = False,
                 mask_key: bytes | None = None, rsv: int = 0, strict: bool = True) -> bytes:
    if strict:
        if opcode not in VALID_OPCODES:
            raise ValueError(f"Reserved or invalid opcode: 0x{opcode:x}")
        if rsv != 0:
            raise ValueError("Non-zero RSV bits without negotiated extension")
        if opcode >= 0x8 and (not fin or len(payload) > 125):
            raise ValueError("Control frames must not be fragmented and payload <= 125 bytes (RFC 6455 §5.5)")
        if opcode == 0x8:
            validate_close_payload(payload)
    b0 = (0x80 if fin else 0) | ((rsv & 0x7) << 4) | (opcode & 0x0F)
    n = len(payload)
    mbit = 0x80 if masked else 0
    if n <= 125:
        hdr = bytes([b0, mbit | n])
    elif n <= 65535:
        hdr = struct.pack("!BBH", b0, mbit | 126, n)
    else:
        hdr = struct.pack("!BBQ", b0, mbit | 127, n)
    if masked:
        key = mask_key if mask_key is not None else os.urandom(4)
        if len(key) != 4:
            raise ValueError("Masking key must be 4 bytes")
        return hdr + key + xor_mask(payload, key)
    return hdr + payload

def decode_frame(data: bytes, strict: bool = True) -> dict:
    if len(data) < 2:
        raise ValueError("Truncated WebSocket frame header")
    b0, b1 = data[0], data[1]
    fin = bool(b0 & 0x80)
    rsv = (b0 >> 4) & 0x7
    opcode = b0 & 0x0F
    masked = bool(b1 & 0x80)
    length = b1 & 0x7F
    pos = 2
    if strict:
        if rsv != 0:
            raise ValueError(f"Non-zero RSV bits ({rsv}) without negotiated extension (RFC 6455 §5.2)")
        if opcode not in VALID_OPCODES:
            raise ValueError(f"Reserved opcode: 0x{opcode:x}")
    if length == 126:
        if len(data) < pos + 2: raise ValueError("Truncated 16-bit extended length")
        length = struct.unpack("!H", data[pos:pos + 2])[0]; pos += 2
        if strict and length < 126:
            raise ValueError("Non-minimal 16-bit payload length encoding (RFC 6455 §5.2)")
    elif length == 127:
        if len(data) < pos + 8: raise ValueError("Truncated 64-bit extended length")
        length = struct.unpack("!Q", data[pos:pos + 8])[0]; pos += 8
        if strict and (length & (1 << 63)):
            raise ValueError("64-bit payload length MSB must be 0 (RFC 6455 §5.2)")
        if strict and length < 65536:
            raise ValueError("Non-minimal 64-bit payload length encoding (RFC 6455 §5.2)")
    if strict and opcode >= 0x8 and (not fin or length > 125):
        raise ValueError("Control frame fragmented or payload > 125 bytes (RFC 6455 §5.5)")
    mask_key = None
    if masked:
        if len(data) < pos + 4: raise ValueError("Truncated masking key")
        mask_key = data[pos:pos + 4]; pos += 4
    if len(data) < pos + length:
        raise ValueError("Truncated payload")
    raw = data[pos:pos + length]
    payload = xor_mask(raw, mask_key) if masked else raw
    if strict and opcode == 0x8:
        validate_close_payload(payload)
    return {"fin": fin, "rsv": rsv, "opcode": opcode, "masked": masked, "payload": payload, "consumed": pos + length}
