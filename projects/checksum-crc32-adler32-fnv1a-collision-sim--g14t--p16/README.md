# 校验和与非加密哈希抗碰撞/雪崩效应模拟器 (CRC-32 / CRC-32C / Adler-32 / FNV-1a / MurmurHash3)

- **批次 / 槽位**: `20261230-g14t` / `P16`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/checksum_primitives.py`
- **独立评审**: 1 独立评审 (Interactive/Visual/AI/Systems)
- **视觉复验**: `not_applicable_library_sim`

## 项目简介

从零实现 IEEE CRC-32、iSCSI Castagnoli CRC-32C、RFC 1950 Adler-32、64 位 FNV-1a 与 32 位 MurmurHash3，支持流式增量更新、突发位翻转检错率对比、短键碰撞测试与按输出位宽归一化的雪崩效应评估。

## 核心机制

严格对齐 `zlib.crc32` 与 `zlib.adler32` 标准测试向量（如 `123456789`），提供 `init` 参数支持分块流式续算；将雪崩评分函数 `avalanche_score` 参数化支持 `out_bits=32/64`，准确量化 FNV-1a-64 的 64 位翻转扩散特性。

## V2–V3 实测结果与验收结论

全部 V2 校验和与哈希单测 PASS：CRC-32/Adler-32 与标准库 `zlib` 100% 比特一致，流式分块续算与整包计算一致，突发位错误检错率、MurmurHash3 尾部字节分支及 64 位雪崩评分（`out_bits=64`）全部验证通过。

## V2 独立对抗评审整改摘要

- 将 `avalanche_score` 升级为支持可配置位宽 `out_bits`（修复 64 位 FNV-1a 按 32 位统计失真问题）。
- 为 CRC-32、CRC-32C 与 Adler-32 新增流式增量 `init` 参数，并补充突发位翻转检错率与 MurmurHash3 1/2/3 字节尾部覆盖测试。

## 参考项目与文献

- https://docbox.etsi.org/reference/ietf/RFC/RFC1950.pdf
- https://www.ietf.org/archive/id/draft-eastlake-fnv-22.html
- https://github.com/aappleby/smhasher
- https://datatracker.ietf.org/doc/html/rfc3385
- https://ceng2.ktu.edu.tr/~cevhers/ders_materyal/bil311_bilgisayar_mimarisi/supplementary_docs/crc_algorithms.pdf
