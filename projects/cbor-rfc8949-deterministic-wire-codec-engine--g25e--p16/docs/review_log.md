# Independent Adversarial Review & V2 Remediation Log — P16 (RFC 8949 CBOR Core Deterministic Wire-Format Binary Codec Engine)

- **Batch**: `20261231-g25e`
- **Stage**: `V3` (Post-remediation verified)
- **Independent Reviewers**: R5 (Systems & Interactive QA)

## V2 Remediations Applied & Verified

- Closed all 3 R5 P0s: strict_canonical=True now rejects indefinite-length bstr/tstr/array/map, non-canonical float32/float64/NaN encodings, and duplicate keys in both definite and indefinite maps.
- Enforced RFC 8949 §3.2.3 forbidding nested indefinite-length string chunks, added MAX_DECODE_DEPTH=64 recursion guard, and wrapped unhashable map keys in CBORDecodeError.
- Added adversarial wire-format unit tests covering all strict-canonical rejection vectors.

## Final Verification
- `python3 -m unittest discover -s tests`: **PASS**
