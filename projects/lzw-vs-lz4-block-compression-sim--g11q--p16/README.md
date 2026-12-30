# Pure-Python Block Compression Engine: LZW Dictionary Coding vs LZ4 Block Format

- **批次 / 槽位**: `20261230-g11q` / `P16`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/block_compress.py`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Pure-Python lossless block compression lab implementing 16-bit LZW dictionary coding and spec-compatible LZ4 block compression/decompression with overlapping RLE match support.

## 核心机制

LZW KwKwK decoder with [256, 65535] max_codes & initial-code validation, LZ4 block token + extended literal/match lengths + 16-bit LE back-reference offsets, and exhaustive short-input & corruption tests.

## V2–V3 实测结果与验收结论

All V2 LZW/LZ4 tests PASS including lossless roundtrip for all short lengths 0..19, >90% compression on repetitive payloads, max_codes bounds validation, and corrupt initial-code/offset/truncated-payload ValueError handling.

## V2 独立对抗评审整改摘要

- Added 256<=max_codes<=65535 guards in lzw_compress/lzw_decompress and raised ValueError (not KeyError) on corrupt initial LZW code >=256.
- Expanded unit tests covering short inputs 0..19 and corrupt LZW/LZ4 payloads.

## 参考项目与文献

- https://www.semanticscholar.org/paper/A-Technique-for-High-Performance-Data-Compression-Welch/15957c2a8dc85e5066e393da9ab70883876521ea
- https://www.loc.gov/preservation/digital/formats/fdd/fdd000135.shtml
- https://github.com/lz4/lz4
- https://github.com/lz4/lz4/blob/dev/doc/lz4_Block_format.md
