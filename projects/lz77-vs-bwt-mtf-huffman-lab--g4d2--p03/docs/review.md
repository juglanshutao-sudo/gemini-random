# Independent Adversarial Review — P03 (`lz77-vs-bwt-mtf-huffman-lab--g4d2--p03`)

- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Verdict After V2 Remediation**: PASS (all unit/regression tests passing)

## Findings & V2 Remediation

- Validated LZ77 bounds (`1 <= window <= 65535`, `3 <= max_match <= 255`, `1 <= dist <= len(out)`) to eliminate silent corruption on malformed streams.
- Added a 1-byte stored-block fallback header across all 3 pipelines, capping random-noise expansion at 3,201 bytes (8.002 bpb).
- Implemented a genuine RLE0 (RUNA/RUNB-style) zero-run stage inside `BWT+MTF+RLE0+Huff`.
- Normalized all 4 corpora to exact 3,200 bytes with 3-repeat median KiB/s throughput and added adaptive-model rescaling (`>16384`) + edge-case round-trip tests.

## Visual & Environment Verification Notes

- `visual_verification`: `verified_via_view_file`
- Sandbox limitations honestly recorded: no GitHub remote credentials in container (`completed_local_pending_remote_push`); headless Chromium is blocked by container zygote/seccomp for HTML UIs (`P10`–`P13`), while PNG charts (`P01`–`P04`) were visually inspected via `view_file`.
