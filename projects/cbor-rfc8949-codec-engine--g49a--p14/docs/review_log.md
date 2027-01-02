# Review Log — P14 RFC 8949 CBOR Deterministic Codec Engine

## Independent Adversarial Review (R5 — Studios & Systems Engines QA)
- [P1] Decoder silently overwrote duplicate map keys instead of raising an error; encoder allowed Python `1` vs `True` key collisions in maps.
- [P1] Major type 6 (`CBORTag`) was not implemented.
- [P1] Float encoding did not enforce RFC 8949 Core Deterministic shortest-width representation or canonical quiet NaN (`0xf97e00`).

## V2 Remediation & Verification
- Added `CBORTag` dataclass supporting Major 6 encode/decode round-trips.
- Enforced strict duplicate-key detection (distinguishing `type(k)` so `1` and `True` do not collide silently) during both decode and deterministic encode.
- Implemented RFC 8949 shortest-form IEEE-754 float16/32/64 encoding and canonical NaN (`b"\xf9\x7e\x00"`).
- Verified with expanded RFC 8949 unit tests (`unittest`).
