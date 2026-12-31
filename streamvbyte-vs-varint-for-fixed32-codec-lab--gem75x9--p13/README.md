# StreamVByte vs LEB128 Varint / FoR-128 / Fixed-32 整数编解码探索实验

- **项目编号**：`streamvbyte-vs-varint-for-fixed32-codec-lab--gem75x9--p13`（Batch `20270101-gem-75x9` / `P13`）
- **类别**：D · 探索性算法与系统科学基准实验
- **入口文件**：`experiment.py`
- **独立评审**：3 名独立评审员已完成审阅并复验通过（V3）

## 项目简介

12 种子（n=20,000 uint32, df=11, t_crit=2.201）无损整数压缩探索实验：在含 2% 离群尖峰的倒排索引 gap 分布上，StreamVByte 压缩至 1.2703 B/int，显著优于 Fixed-32（4.0002 B/int, t=-11086）和受离群值膨胀的 FoR-128（1.9120 B/int, t=-115.56），且在均匀 uint32 上避开 LEB128 的 5 字节最坏膨胀（4.2465 vs 4.9375 B/int）；但在纯 Python 无 SIMD 条件下，LEB128 在 postings_gaps 上体积更小（1.0369 B/int）且标量解码更快（1.27 vs 3.85 ms），且 StreamVByte 在均匀分布上相对 Fixed-32 仍有 +6.2% 控制字节开销。官方结论：有条件成立。

## 探索性研发假设与结论

- **核心假设**：StreamVByte 通过分离控制字节与数据字节，在含离群尖峰的 postings_gaps 分布上可显著压缩体积并规避 FoR-128 块内位宽膨胀与 LEB128 在均匀 uint32 下的 5 字节最坏膨胀，但会在高熵均匀分布上引入固定控制字节开销且在无 SIMD 标量实现下不具解码速度优势。
- **失败判据**：若任一编解码器出现无损往返失败，或 StreamVByte 在 postings_gaps 未优于 Fixed-32/FoR-128，或在 uniform_u32 未优于 LEB128，则假设不成立。
- **官方结论**：**有条件成立**

## V0–V3 迭代记录

- **V0**：完成历史 1,184 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）综合评 NEEDS_FIX（结论表述精确度）：核验四种编解码器 100% 无损往返与 12 种子统计准确；指出 verdict_detail 中 `~1.28 bytes/int` 应精确为 `~1.27 bytes/int`（1.2703），并应正面说明纯 Python 标量下 LEB128 在 postings_gaps 上同时优于 StreamVByte。
- **V3**：将目录规范归位至仓库根目录；修正 verdict_detail 为 `~1.27 bytes/int` 并如实披露纯 Python 标量下 LEB128 的体积与解码优势，重跑 12 种子实验复验通过。

## 权威参考资料

- [Lemire, D. et al. (2018) — Stream VByte: Faster Byte-Oriented Integer Compression, Information Processing Letters](https://arxiv.org/abs/1709.08990)
- [Lemire, D. & Boytsov, L. (2015) — Decoding Billions of Integers per Second through Vectorization, Software: Practice and Experience](https://arxiv.org/abs/1209.2137)
- [Protocol Buffers — Base 128 Varints Encoding Specification](https://protobuf.dev/programming-guides/encoding/#varints)
