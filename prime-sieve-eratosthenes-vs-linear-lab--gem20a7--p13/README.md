# 探索研发：素数筛法渐近复杂度与 CPython 常数因子（埃氏筛 vs 奇偶压缩 vs 欧拉线性筛 vs 分段筛）实验室

- **项目编号**：`prime-sieve-eratosthenes-vs-linear-lab--gem20a7--p13`（Batch `20261230-gem-20a7` / `P13`）
- **类别**：`E` — 探索性算法与基准研究
- **入口文件**：`prime_sieve_lab.py`
- **当前状态**：`已完成`（`V3`）

## 简介

12 次随机顺序试验在 N=10^5..2×10^6 规模下对比经典埃氏筛、奇数压缩 bytearray 筛、理论 O(N) 欧拉线性筛与 32KB 分段埃氏筛，实证量化 CPython 字节码解释开销与 C 层切片赋值的常数因子鸿沟。

## 探索研发结论

- **官方结论标签**：`部分成立`
- **独立评审数量**：3 名独立只读评审员完成 V2 审计并在 V3 复验
- **实验产物**：`results.json` 与 `benchmark_plot.png`（已视觉核验）

## 迭代记录（V0–V3）

- **V0**：完成历史 304 项目程序化零重叠查重并在 `lab/coordination` 登记立项。
- **V1**：完成核心功能实现、单元测试 / 数值验证脚本与首轮基准图表生成。
- **V2**：3 名独立评审确认四算法在 n=0..1000 及 pi(10^5)=9592 严格一致、随机化执行顺序设计严谨，指出 results.json 缺少 IQR 离散度统计及分段筛未做奇数压缩的对比说明。
- **V3**：在 results.json 补齐全部 4 规模的 IQR 离散度统计并重跑 12 种子基准：N=2×10^6（pi=148,933）下奇数压缩 bytearray 筛（11.33ms）较理论 O(N) 欧拉线性筛（218.06ms）快 19.25×（H1 通过）；32KB 分段筛（14.09ms）受 Python 外层块循环与分片分配开销拖累未超过奇数压缩筛（1.24×，H2 否证），官方结论维持「部分成立」。

## 参考资料

- [Gries & Misra (1978) — A Linear Sieve Algorithm for Finding Prime Numbers (CACM)](https://dl.acm.org/doi/10.1145/359657.359660)
- [CP-Algorithms — Sieve of Eratosthenes & Linear Sieve](https://cp-algorithms.com/algebra/prime-sieve-linear.html)
- [Kim Walisch — Segmented Sieve of Eratosthenes (primesieve)](https://github.com/kimwalisch/primesieve/wiki/Segmented-sieve-of-Eratosthenes)
