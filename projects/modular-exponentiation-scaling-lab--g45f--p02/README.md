# 大整数模幂算法跨指数密度基准台 (Binary vs Fixed-Window vs Sliding-Window vs Montgomery Ladder)

- **批次 / 槽位**：`20270101-g45f` / `P02`
- **分类**：`F`（探索研发：`True`，真实需求：`False`）
- **入口**：`src/benchmark.py`
- **状态**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

在 64–2048 比特模数与指数下，对比二进制平方乘、固定窗口（k=4）、滑动窗口（k=4）与恒定操作数 Montgomery Ladder 在稠密随机指数（~50% 1-bit）与稀疏指数（Hamming 权重=8）两种工况下的 CPU 耗时与侧信道操作数不变性。

## 核心机制与 V2 整改结论

V2 限制窗口宽度 `k <= 20` 并按 `min(k, max(1, exp.bit_length()))` 自适应钳位消除 `O(2^k)` 内存爆炸风险（R1 P1），提高循环上限至 50000 并采用 3 次中位数校准+GC 隔离（R2 P1）；实测 2048-bit 稠密指数下滑动窗口 17.9814 ms 较二进制平方乘（22.7338 ms）提速 20.9%，而稀疏工况下 Montgomery Ladder 仍稳定在 30.7657 ms（与稠密 30.7837 ms 仅差 0.06%），直观验证了恒定操作数抗汉明权重泄漏特征。

## V2 基准实验图表

![Benchmark](assets/benchmark.png)

## 真实参照项目与差距分析

- https://github.com/openssl/openssl
- https://github.com/aleaxit/gmpy
- https://github.com/Legrandin/pycryptodome

**差距分析**：OpenSSL/GMP 使用底层汇编 Montgomery 约简（REDC）与常数时间查表（scatter-gather）抵御缓存侧信道；本项目在纯 Python 大整数层剥离底层乘法差异，清晰揭示不同求幂算法在稠密 vs 稀疏指数下的乘法次数与操作数不变性权衡。

## 独立对抗评审与验收

- **评审覆盖**：3 independent reviewers (R1 Algorithm Correctness, R2 Benchmark Methodology, R3 Visualization & Data Integrity)
- **评审与整改摘要**：R1 发现固定/滑动窗口未限制大 k 导致 O(2^k) OOM；R2 建议提高低比特循环上限并记录 loops/python_version；R3 建议在稀疏子图添加 Montgomery Ladder 操作数不变性说明。V2 全部修复并完成视觉复验。
- **视觉验证状态**：`passed_real_png_visual_inspection`
- **自动化测试**：`python3 -m unittest discover -s tests` 全部通过。
