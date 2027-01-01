# 斐波那契编码 vs Elias Gamma / Delta / LEB128 Varint 压缩率与抗比特翻转对比实验

- **项目编号**：`fibonacci-code-vs-elias-gamma-delta-varint-lab--gem91n6--p11`（批次 `20270101-gem-91n6` · 槽位 `P11`）
- **分类**：`D` — 探索性算法与系统基准实验
- **迭代状态**：`V3` 已完成（独立评审数：`3`）
- **官方实验结论**：`部分成立`（12 种子配对 t 检验，`df=11, t_crit=2.201`）

## 简介与核心结果

12 种子配对 t 检验（df=11, N=2500）：在 Geometric(p=0.25) 上 Elias Gamma (3.6427 bpi) 显著优于 Fibonacci (3.8030 bpi, t=24.00)；在 Wide Uniform[1,1e5] 上 LEB128 Varint (22.7128) 最优而 Fibonacci (23.0573) 与 Elias Delta (23.0582) 持平；但 Fibonacci 凭借 11 自同步定界符将单比特翻转破坏稳定限制在 1.92 符号（vs Delta 19.42），官方结论：部分成立。

## 快速运行

- 入口文件：`experiment.py`
- 运行方式：`python3 experiment.py`

## V0–V3 迭代与独立评审修复

- **V0**：完成历史批次去重登记与权威参照调研。
- **V1**：完成核心功能实现、单元测试/验证器/12 种子基准实验。
- **V2**：由 3 名独立只读子智能体执行代码与实验审查。
- **V3**：根据 3 名独立评审（NEEDS_FIX）重写 results.json 中与实测矛盾的硬编码 note 字段使其严格忠于实测数据（部分成立），并在 fib_decode_stream() 中增加 k < len(FIBS) 越界保护，重跑 12 种子基准与图表复验通过。

## 权威参照（References）

- [A. S. Fraenkel & S. T. Klein, Robust Universal Complete Codes for Transmission and Compression (Discrete Applied Math, 1996)](https://www.sciencedirect.com/science/article/pii/0166218X9300116H)
- [P. Elias, Universal Codeword Sets and Representations of the Integers (IEEE Trans. IT, 1975)](https://ieeexplore.ieee.org/document/1055349)
- [D. Salomon, Variable-Length Codes for Data Compression (Springer, 2007)](https://link.springer.com/book/10.1007/978-1-84628-959-0)
