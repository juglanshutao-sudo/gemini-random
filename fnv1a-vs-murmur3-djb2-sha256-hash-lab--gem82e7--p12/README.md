# FNV-1a vs MurmurHash3 / DJB2 / SHA-256 哈希雪崩与分桶均匀性探索评测

- **项目编号**：`fnv1a-vs-murmur3-djb2-sha256-hash-lab--gem82e7--p12`
- **所属批次**：`20270101-gem-82e7`（槽位 `P12`，类别 `D`）
- **入口文件**：`experiment.py / results.json / benchmark_plot.png`
- **独立评审人数**：3
- **官方结论**：`成立`

## 简介

12 种子可复现 32 位哈希函数雪崩效应（SAC 偏置）与低熵结构化键分桶 χ²/dof 评测，官方结论「成立」：Murmur3_32 的 SAC 偏置低至 0.0032（与 SHA256_32 的 0.0028 统计相当，且 χ²/dof=1.004），显著优于 FNV1a_32（0.0707）与 DJB2_32（0.2035，χ²/dof=2.785）。

## 迭代与独立评审复验（V0–V3）

- **V0**：完成立项登记、文献/需求对照与原型骨架搭建。
- **V1**：完成核心实现与首轮自动化测试/基准实验。
- **V2**：完成 3 名独立评审员代码与实验审查。
- **V3**：三名独立评审建议将 χ² 归一化分母由 n_buckets 改为自由度 n_buckets−1=4095，并在 results.json 显式标注 hashlib.sha256（C 扩展）与纯 Python 循环的耗时口径差异 → V3 已全部补齐并重跑复验。

## 参考资料

- [Appleby — SMHasher & MurmurHash3 Specification](https://github.com/aappleby/smhasher)
- [Fowler, Noll, Vo — The FNV Non-Cryptographic Hash Algorithm (IETF Draft)](https://datatracker.ietf.org/doc/html/draft-eastlake-fnv)
- [NIST FIPS 180-4 — Secure Hash Standard (SHA-256)](https://csrc.nist.gov/publications/detail/fips/180/4/final)
