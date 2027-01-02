"""Pure-Python Standard MIDI File (SMF Format 0 & 1) binary codec V2 (strict bounds & SMF running-status clearing)."""

import struct


def encode_vlq(value: int) -> bytes:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0 or value > 0x0FFFFFFF:
        raise ValueError("VLQ value must be int in [0, 0x0FFFFFFF]")
    out = [value & 0x7F]
    value >>= 7
    while value:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(out))


def decode_vlq(data: bytes, pos: int, end: int | None = None) -> tuple[int, int]:
    limit = len(data) if end is None else min(len(data), end)
    val = 0
    for _ in range(4):
        if pos >= limit:
            raise ValueError("Truncated VLQ")
        b = data[pos]
        pos += 1
        val = (val << 7) | (b & 0x7F)
        if not (b & 0x80):
            return val, pos
    raise ValueError("VLQ exceeds 4 bytes")


def _chk_range(val, lo: int, hi: int, name: str) -> int:
    if isinstance(val, bool) or not isinstance(val, int) or not (lo <= val <= hi):
        raise ValueError(f"{name} must be int in [{lo}, {hi}]")
    return val


def encode_smf(tracks: list[list[dict]], ppq: int = 480, fmt: int | None = None) -> bytes:
    if not tracks:
        raise ValueError("At least one track required")
    _chk_range(ppq, 1, 0x7FFF, "ppq")
    if fmt is None:
        fmt = 0 if len(tracks) == 1 else 1
    _chk_range(fmt, 0, 2, "fmt")
    if fmt == 0 and len(tracks) != 1:
        raise ValueError("SMF format 0 requires exactly 1 track")
    out = bytearray(struct.pack(">4sIHHH", b"MThd", 6, fmt, len(tracks), ppq))

    for trk in tracks:
        body = bytearray()
        has_eot = False
        for ev in trk:
            body.extend(encode_vlq(ev["delta"]))
            kind = ev["type"]
            if kind == "note_on":
                ch = _chk_range(ev["channel"], 0, 15, "channel")
                note = _chk_range(ev["note"], 0, 127, "note")
                vel = _chk_range(ev["velocity"], 0, 127, "velocity")
                body.extend(bytes([0x90 | ch, note, vel]))
            elif kind == "note_off":
                ch = _chk_range(ev["channel"], 0, 15, "channel")
                note = _chk_range(ev["note"], 0, 127, "note")
                vel = _chk_range(ev["velocity"], 0, 127, "velocity")
                body.extend(bytes([0x80 | ch, note, vel]))
            elif kind == "program_change":
                ch = _chk_range(ev["channel"], 0, 15, "channel")
                prog = _chk_range(ev["program"], 0, 127, "program")
                body.extend(bytes([0xC0 | ch, prog]))
            elif kind == "meta":
                mtype = _chk_range(ev["meta_type"], 0, 127, "meta_type")
                payload = bytes(ev["data"])
                body.extend(bytes([0xFF, mtype]))
                body.extend(encode_vlq(len(payload)))
                body.extend(payload)
                if mtype == 0x2F:
                    has_eot = True
            else:
                raise ValueError(f"Unsupported event type: {kind}")
        if not has_eot:
            body.extend(b"\x00\xFF\x2F\x00")
        out.extend(struct.pack(">4sI", b"MTrk", len(body)))
        out.extend(body)
    return bytes(out)


def decode_smf(data: bytes) -> dict:
    if len(data) < 14 or data[:4] != b"MThd":
        raise ValueError("Invalid SMF header")
    hdr_len = struct.unpack_from(">I", data, 4)[0]
    if hdr_len < 6 or 8 + hdr_len > len(data):
        raise ValueError(f"Invalid MThd header length: {hdr_len}")
    fmt, ntracks, ppq = struct.unpack_from(">HHH", data, 8)
    pos = 8 + hdr_len
    tracks: list[list[dict]] = []

    def need(k: int, end_pos: int) -> None:
        if pos + k > end_pos:
            raise ValueError("Truncated MIDI event payload")

    for _ in range(ntracks):
        if pos + 8 > len(data) or data[pos:pos + 4] != b"MTrk":
            raise ValueError("Missing MTrk chunk")
        tlen = struct.unpack_from(">I", data, pos + 4)[0]
        pos += 8
        end = pos + tlen
        if end > len(data):
            raise ValueError("Truncated MTrk chunk")
        events: list[dict] = []
        running_status = 0
        while pos < end:
            delta, pos = decode_vlq(data, pos, end)
            if pos >= end:
                raise ValueError("Truncated event status")
            status = data[pos]
            if status & 0x80:
                pos += 1
                if status < 0xF0:
                    running_status = status
                else:
                    # Per SMF specification, Meta (0xFF) and SysEx (0xF0/0xF7) cancel running status
                    running_status = 0
            else:
                if running_status == 0:
                    raise ValueError("Data byte without active running status")
                status = running_status

            hi = status & 0xF0
            ch = status & 0x0F
            if status == 0xFF:
                need(1, end)
                mtype = data[pos]; pos += 1
                mlen, pos = decode_vlq(data, pos, end)
                need(mlen, end)
                payload = data[pos:pos + mlen]; pos += mlen
                events.append({"delta": delta, "type": "meta", "meta_type": mtype, "data": payload})
            elif status in (0xF0, 0xF7):
                slen, pos = decode_vlq(data, pos, end)
                need(slen, end)
                payload = data[pos:pos + slen]; pos += slen
                events.append({"delta": delta, "type": "sysex", "data": payload})
            elif hi == 0x90:
                need(2, end)
                note, vel = data[pos], data[pos + 1]; pos += 2
                events.append({"delta": delta, "type": "note_on", "channel": ch, "note": note, "velocity": vel})
            elif hi == 0x80:
                need(2, end)
                note, vel = data[pos], data[pos + 1]; pos += 2
                events.append({"delta": delta, "type": "note_off", "channel": ch, "note": note, "velocity": vel})
            elif hi == 0xC0:
                need(1, end)
                prog = data[pos]; pos += 1
                events.append({"delta": delta, "type": "program_change", "channel": ch, "program": prog})
            elif hi in (0xA0, 0xB0, 0xE0):
                need(2, end)
                d1, d2 = data[pos], data[pos + 1]; pos += 2
                events.append({"delta": delta, "type": f"status_{hi:02x}", "channel": ch, "d1": d1, "d2": d2})
            elif hi == 0xD0:
                need(1, end)
                d1 = data[pos]; pos += 1
                events.append({"delta": delta, "type": "channel_pressure", "channel": ch, "d1": d1})
            else:
                raise ValueError(f"Unsupported MIDI status: 0x{status:02x}")
        tracks.append(events)
    return {"format": fmt, "ppq": ppq, "tracks": tracks}
