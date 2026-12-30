# Review & Remediation Log — P16 (lzw-vs-lz4-block-compression-sim--g11q--p16)

- **Batch**: `20261230-g11q`
- **Review Coverage**: 1 independent reviewer (Interactive/AI/Systems)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_cli`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Added 256<=max_codes<=65535 guards in lzw_compress/lzw_decompress and raised ValueError (not KeyError) on corrupt initial LZW code >=256.
- Expanded unit tests covering short inputs 0..19 and corrupt LZW/LZ4 payloads.

## Post-Remediation Verification

All V2 LZW/LZ4 tests PASS including lossless roundtrip for all short lengths 0..19, >90% compression on repetitive payloads, max_codes bounds validation, and corrupt initial-code/offset/truncated-payload ValueError handling.
