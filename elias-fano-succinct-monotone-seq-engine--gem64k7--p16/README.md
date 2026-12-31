# Elias-Fano 简洁单调序列编码与 next_geq 检索零依赖引擎

- **项目编号**：`elias-fano-succinct-monotone-seq-engine--gem64k7--p16`
- **所属批次**：`20261231-gem-64k7`（槽位 `P16`）
- **分类**：C · 真实需求安全审计、协议调试与工程工具
- **状态**：已完成（V3）
- **入口文件**：`elias_fano.py`

## 项目概述

零外部依赖的 Elias-Fano 简洁单调整数序列编码与检索引擎，支持 O(1) 随机 access 与快速 next_geq 跳跃查询，完整计量位图与 select1/select0 采样索引空间开销（10k DocID 原始位图 8.56 bits/elem、含索引 9.85 bits/elem，压缩 3.25x）。

## 真实需求证据

倒排索引、时序数据库与列式存储引擎普遍需要对单调递增整数序列（如 DocID、时间戳）进行极高压缩并支持 O(1) 随机访问与快速 next_geq 跳跃检索，Elias-Fano 编码是 Lucene/Pisa/Folly 的核心基础数据结构。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 1,008 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS_WITH_FIXES：指出 space_bits() 漏计 select1/select0 采样索引表约 30% 开销、select0(k) 越界未抛 IndexError、theoretical_bits() 应用精确连续公式 2+log2(u/n)。
- **V3**：已将 space_bits() 修正为包含 bitvector + select1/select0 采样索引全量开销，新增 bitvector_bits() 区分原始位图，修复 select0 越界抛出 IndexError 与 next_geq 边界保护；实测 6 边界用例 + 20 轮 3,000 次随机检索全通过，10k DocID 原始位图 8.56 bits/elem（理论 8.64），含索引总计 9.85 bits/elem（较 32-bit 压缩 3.25x）。

## 参考资料

- [Elias, P. (1974) — Efficient Storage and Retrieval by Content and Address of Static Files, Journal of the ACM 21(2):246–260](https://doi.org/10.1145/321812.321820)
- [Vigna, S. (2013) — Quasi-Succinct Indices, ACM WSDM 2013](https://doi.org/10.1145/2433396.2433409)
- [Ottaviano, G. & Venturini, R. (2014) — Partitioned Elias-Fano Indexes, ACM SIGIR 2014](https://doi.org/10.1145/2600428.2609615)
