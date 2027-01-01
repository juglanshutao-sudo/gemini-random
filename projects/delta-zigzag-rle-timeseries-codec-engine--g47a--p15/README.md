# Delta-of-Delta + ZigZag + Varint/RLE Time-Series Codec Engine

- **Batch / Slot**: `20270101-g47a` / `P15`
- **Category**: `G` | **Exploration R&D**: `False` | **Real-Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)
- **Independent Adversarial Review**: R5 (c_8683272480e71a09 Studios & Engines QA)

## Overview
Zero-dependency time-series integer compression engine combining 2nd-order Delta-of-Delta (Gorilla-style) encoding, ZigZag signed-to-unsigned mapping, LEB128 varint framing, and zero-run RLE with hardened int64 wrap-around and zip-bomb decoding guards.

## Verified V2/V3 Highlights
- Achieves high compression on regular-interval timestamps via Delta-of-Delta + Zero-RLE (`2/2` unit tests PASS).
- R5 P0 fix: eliminates signed int64 Delta/DoD `OverflowError` via arbitrary-precision ZigZag varints, rejects overlong/truncated varints, and enforces `max_count` zip-bomb guard on RLE decoding.

## Reference Projects & Gap Analysis
- **[Facebook Gorilla (Pelkonen et al., VLDB 2015)](https://www.vldb.org/pvldb/vol8/p1816-teller.pdf)** — Gap: Bit-level production C++ TSDB codec; this engine implements a clean byte-aligned Delta-of-Delta + ZigZag + Varint + Zero-RLE variant in pure Python.
- **[Apache Parquet DELTA_BINARY_PACKED](https://parquet.apache.org/docs/file-format/data-pages/encodings/)** — Gap: Block-level columnar format tightly coupled to Parquet metadata; lacks a standalone lightweight codec.
- **[Prometheus TSDB XOR/Varint Chunk Encoding](https://prometheus.io/docs/prometheus/latest/storage/)** — Gap: Embedded Go storage engine rather than an inspectable, unit-tested standalone codec.

## Verification
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
See `docs/review_log.md` for full independent adversarial review findings and V2 remediations.
