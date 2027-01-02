# Standard MIDI File (SMF) & VLQ Binary Codec Engine

- **Batch**: `20270101-g50a` | **Slot**: `P16` | **Category**: `G` | **Track**: `standard` | **Stage**: `V3`

## Overview

Zero-dependency Standard MIDI File (SMF Format 0/1) binary encoder/decoder supporting Variable-Length Quantity (VLQ) coding, running status rules, Meta/SysEx framing, tempo map extraction, and strict truncation/bounds validation.

## Reference Projects & Gap Analysis

- [mido (MIDI Objects for Python)](https://mido.readthedocs.io/): Popular Python MIDI library; our engine is a zero-dependency SMF binary codec with strict adversarial truncation & running-status compliance.
- [pretty_midi](https://craffel.github.io/pretty-midi/): High-level MIR library wrapping mido; our codec exposes exact raw VLQ, track-chunk, and SMF byte-level round-trip verification.
- [Standard MIDI-File Format Spec 1.1](https://www.midi.org/specifications): Official specification; our V2 decoder strictly clears running status on Meta/SysEx events and rejects truncated payloads with `ValueError`.

## Key Verification & Empirical Findings (V2 -> V3)

Verified lossless SMF Format 0/1 round-trip encoding/decoding, VLQ boundary values (0..0x0FFFFFFF), strict running-status clearing on Meta/SysEx, and safe `ValueError` rejection on truncated headers/tracks/events.

## Independent Adversarial Review & V2 Remediation Summary

- R5 (Studios & Systems QA): Found P0 bugs in `decode_smf()` failing to clear `running_status` on Meta/SysEx, silently accepting truncated Meta/SysEx payloads, and raising raw `IndexError` on truncated channel events, plus P1 `hdr_len < 6`, track-boundary `decode_vlq`, and `encode_smf` range checks. All remediated and unit-tested in V2.

## Quick Start & Reproducibility

```bash
python3 -m unittest discover -s tests -v
```

## Environment & Delivery Notes

- Repository status: `completed_local_pending_remote_push` (sandbox lacks GitHub remote credentials).
