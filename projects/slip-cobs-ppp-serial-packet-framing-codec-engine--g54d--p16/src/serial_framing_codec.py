"""SLIP (RFC 1055) + COBS (Consistent Overhead Byte Stuffing) + CRC-16/CCITT-FALSE Serial Framing Codec."""
from __future__ import annotations
import json
import os
import random
from typing import List, Tuple

SLIP_END = 0xC0
SLIP_ESC = 0xDB
SLIP_ESC_END = 0xDC
SLIP_ESC_ESC = 0xDD


def crc16_ccitt_false(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if (crc & 0x8000) else (crc << 1) & 0xFFFF
    return crc


def slip_encode(payload: bytes) -> bytes:
    out = bytearray([SLIP_END])
    for b in payload:
        if b == SLIP_END:
            out.extend((SLIP_ESC, SLIP_ESC_END))
        elif b == SLIP_ESC:
            out.extend((SLIP_ESC, SLIP_ESC_ESC))
        else:
            out.append(b)
    out.append(SLIP_END)
    return bytes(out)


def slip_decode(frame: bytes) -> List[bytes]:
    packets: List[bytes] = []
    cur = bytearray()
    esc = False
    for b in frame:
        if esc:
            if b == SLIP_ESC_END:
                cur.append(SLIP_END)
            elif b == SLIP_ESC_ESC:
                cur.append(SLIP_ESC)
            else:
                raise ValueError(f"Invalid SLIP escape byte: 0x{b:02x}")
            esc = False
        elif b == SLIP_END:
            if cur:
                packets.append(bytes(cur))
                cur.clear()
        elif b == SLIP_ESC:
            esc = True
        else:
            cur.append(b)
    if esc:
        raise ValueError("Truncated SLIP escape at end of stream")
    if cur:
        packets.append(bytes(cur))
    return packets


def cobs_encode(payload: bytes) -> bytes:
    """Cheshire & Baker (1999) COBS encoding producing zero-free output terminated by 0x00."""
    out = bytearray()
    code_idx = 0
    out.append(0)
    code = 1
    for b in payload:
        if b == 0:
            out[code_idx] = code
            code_idx = len(out)
            out.append(0)
            code = 1
        else:
            out.append(b)
            code += 1
            if code == 0xFF:
                out[code_idx] = code
                code_idx = len(out)
                out.append(0)
                code = 1
    out[code_idx] = code
    out.append(0x00)
    return bytes(out)


def cobs_decode(frame: bytes) -> bytes:
    if not frame or frame[-1] != 0x00:
        raise ValueError("COBS frame must end with 0x00 delimiter")
    data = frame[:-1]
    if 0x00 in data:
        raise ValueError("Unexpected 0x00 delimiter inside COBS body")
    out = bytearray()
    i = 0
    n = len(data)
    while i < n:
        code = data[i]
        if code == 0 or i + code > n + 1:
            raise ValueError("Corrupted COBS code byte")
        i += 1
        out.extend(data[i:i + code - 1])
        i += code - 1
        if code < 0xFF and i < n:
            out.append(0x00)
    return bytes(out)


def pack_cobs_crc(payload: bytes) -> bytes:
    crc = crc16_ccitt_false(payload)
    return cobs_encode(payload + crc.to_bytes(2, "big"))


def unpack_cobs_crc(frame: bytes) -> bytes:
    raw = cobs_decode(frame)
    if len(raw) < 2:
        raise ValueError("Frame too short for CRC-16")
    payload, rx_crc = raw[:-2], int.from_bytes(raw[-2:], "big")
    if crc16_ccitt_false(payload) != rx_crc:
        raise ValueError("CRC-16/CCITT-FALSE mismatch")
    return payload


def run_overhead_study(out_dir: str) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rng = random.Random(42)
    sizes = [32, 128, 512, 1024]
    rows = []
    for sz in sizes:
        rand_data = bytes(rng.randrange(256) for _ in range(sz))
        worst_slip = bytes([SLIP_END] * sz)
        rows.append({
            "payload_bytes": sz,
            "slip_random_overhead_pct": round(100.0 * (len(slip_encode(rand_data)) - sz) / sz, 2),
            "slip_worst_overhead_pct": round(100.0 * (len(slip_encode(worst_slip)) - sz) / sz, 2),
            "cobs_random_overhead_pct": round(100.0 * (len(cobs_encode(rand_data)) - sz) / sz, 2),
            "cobs_crc_overhead_pct": round(100.0 * (len(pack_cobs_crc(rand_data)) - sz) / sz, 2),
        })

    fig, ax = plt.subplots(figsize=(7.4, 4.4), dpi=140)
    x = [r["payload_bytes"] for r in rows]
    ax.plot(x, [r["slip_worst_overhead_pct"] for r in rows], "o-", lw=2, color="#dc2626", label="SLIP Worst-Case (0xC0 flood)")
    ax.plot(x, [r["slip_random_overhead_pct"] for r in rows], "s-", lw=2, color="#f59e0b", label="SLIP Random Payload")
    ax.plot(x, [r["cobs_random_overhead_pct"] for r in rows], "^-", lw=2, color="#2563eb", label="COBS Bounded Overhead")
    ax.plot(x, [r["cobs_crc_overhead_pct"] for r in rows], "d--", lw=1.8, color="#059669", label="COBS + CRC-16")
    ax.set_title("Serial Framing Wire Overhead: SLIP (RFC 1055) vs COBS")
    ax.set_xlabel("Payload size (bytes)")
    ax.set_ylabel("Wire overhead (%)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "output.png"))
    plt.close(fig)

    summary = {"crc16_check_123456789": f"0x{crc16_ccitt_false(b'123456789'):04X}", "overhead": rows}
    with open(os.path.join(out_dir, "results.json"), "w") as f:
        json.dump(summary, f, indent=2)
    return summary


if __name__ == "__main__":
    out = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(json.dumps(run_overhead_study(out), indent=2))
