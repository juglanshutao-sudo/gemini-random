# ALP 十进制缩放无损浮点压缩 vs Gorilla XOR / Delta-Varint / Raw-64 12 种子探索实验

- **项目 ID**：`alp-float-vs-gorilla-xor-zfp-raw64-ts-lab--gem101y7--p15`
- **批次 / 槽位**：`20270102-gem-101y7` / `P15`
- **分类**：D · 探索研发与对照实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名
- **官方结论标签**：`有条件成立`

## 项目简介

12 种子（N=4096）严格比特精确 IEEE-754 无损浮点时序压缩对照实验（4 项基线均为无损编码：ALP、Gorilla XOR、Delta-Zigzag Varint、Raw-64，不含失真 ZFP）。实测两位小数传感器流上 ALP 仅 6.20 bpv，较 Gorilla XOR（44.57 bpv）降幅 86.1%；但在高熵噪声浮点流上退化为 Raw-64 + 1-bit 块头（64.008 bpv），无法压缩至 64 bpv 以下。官方结论：有条件成立。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,600 项目零重叠核查、真实权威参照调研与规格冻结。
- **V1（核心实现与首轮验证）**：完成可运行源码、单元测试/数值核验或 12 种子对照实验。
- **V2（独立评审）**：完成 3 名独立只读评审，形成缺陷与改进清单。
- **V3（修复与复验）**：综合 3 名独立评审（Reviewer-A/B/C）补齐 1-bit 块模式回退头与真实 IEEE-754 位级 f2u 无损回环校验（显式覆盖 -0.0/NaN/Inf），诚实披露 4 项基线均为无损编码，并将结论由“成立”诚实降级为“有条件成立”。

## 权威参照（≥3）

- [Afroozeh, A. et al. (2023): ALP: Adaptive Lossless floating-Point Compression (Proc. ACM Manag. Data / SIGMOD)](https://doi.org/10.1145/3626717)
- [Pelkonen, T. et al. (2015): Gorilla: A Fast, Scalable, In-Memory Time Series Database (PVLDB)](https://doi.org/10.14778/2824032.2824078)
- [IEEE Std 754-2019: IEEE Standard for Floating-Point Arithmetic](https://doi.org/10.1109/IEEESTD.2019.8766229)
