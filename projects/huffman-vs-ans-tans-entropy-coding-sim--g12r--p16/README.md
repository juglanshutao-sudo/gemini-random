# Canonical Huffman vs rANS vs tANS Entropy Coding Simulator

- **批次 / 槽位**: `20261230-g12r` / `P16`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/entropy_coding.py`
- **独立评审**: 1 独立评审 (Interactive/Visual/Systems)
- **视觉复验**: `not_applicable_library`

## 项目简介

Lossless entropy coding lab implementing true Canonical Huffman (O(N) trie decoding), Range ANS (rANS), and Tabled ANS (tANS / FSE-style finite-state machine) with Shannon entropy limit benchmarking.

## 核心机制

Canonical Huffman length/symbol sorting + trie decoder, guarded rANS (1<=scale_bits<=15 preventing x_max==0 infinite loop), and full tANS (tans_build_table/tans_encode/tans_decode with prime-step symbol spreading achieving within 0.006 bps of Shannon entropy).

## V2–V3 实测结果与验收结论

All V2 Entropy Coding tests PASS: on skewed 90%/7.5%/2.5% source (Shannon H=0.5501 bps), Canonical Huffman=1.1000 bps, rANS=0.5600 bps, tANS=0.5555 bps (within 0.0054 bps of Shannon limit); canonical code ordering and scale_bits<=15 guards verified.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER missing tANS by implementing tans_build_table, tans_encode, and tans_decode with full lossless roundtrip and benchmark integration.
- Fixed BLOCKER rANS infinite loop at scale_bits>16 via 1<=scale_bits<=15 & alphabet-size guards, and upgraded Huffman to true Canonical Huffman with O(N) binary trie decoding.

## 参考项目与文献

- https://pzs.dstu.dp.ua/ComputerGraphics/ic/bibl/huffman.pdf
- https://arxiv.org/abs/1311.2540
- https://web.stanford.edu/class/ee398a/handouts/papers/WittenACM87ArithmCoding.pdf
- https://github.com/rygorous/ryg_rans
