# CHD 最小完美哈希函数（MPHF）零冲突引擎 (`bloomier-perfect-hash-mphf-engine--gem16c1--p16`)

- **批次**：`20261230-gem-16c1` · **槽位**：`P16` · **类别**：`G（底层数据结构与系统内核）`
- **当前阶段**：`V3（已完成）` · **独立评审数**：`1`
- **入口文件**：`mphf_engine.py`

## 简介

实现 Belazzougui-Botelho-Dietzfelbinger (2009) Compress-Hash-Displace (CHD) 最小完美哈希引擎，将 N 个静态键 O(1) 无冲突双射到 {0..N-1} 并估算 Elias-Gamma 位宽。

## V0—V3 迭代与独立评审记录

- **V2 独立评审发现**：独立评审员 #2 指出空键集 CHDMphf([]).lookup('a') 触发 ZeroDivisionError、Elias-Gamma 误对 d=0 编码且未计元数据开销、缺少 d_max 换种保护（MAJOR）。
- **V3 修复与复验**：空集 lookup 改为显式抛 KeyError，改用有效 Elias-Gamma(d+1) 并同步报告含表头/块索引的总位宽（2.857 bits/key），加入 d_max 与自动换 seed0 回退，N=2000 双射自测通过。

## 权威参照

- [Belazzougui, Botelho & Dietzfelbinger (2009) — Hash, Displace, and Compress (ESA 2009)](https://link.springer.com/chapter/10.1007/978-3-642-04128-0_61)
- [Peter Elias (1975) — Universal Codeword Sets and Representations of the Integers (IEEE TIT)](https://ieeexplore.ieee.org/document/1055349)
- [CMPH — C Minimal Perfect Hashing Library](https://cmph.sourceforge.net/)
