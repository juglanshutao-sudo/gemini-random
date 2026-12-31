# Ribbon Filter vs Bloom / Xor-8 / HashSet 静态集合成员测试探索实验

- **项目编号**：`ribbon-filter-vs-bloom-xor-hashset-lab--gem75x9--p11`（Batch `20270101-gem-75x9` / `P11`）
- **类别**：D · 探索性算法与系统科学基准实验
- **入口文件**：`experiment.py`
- **独立评审**：3 名独立评审员已完成审阅并复验通过（V3）

## 项目简介

12 种子（n=2,000, 8,000 负样本查询, df=11, t_crit=2.201）静态过滤器探索实验：Ribbon-8 实测空间 8.64 bits/key 显著低于 Xor-8（9.96 bpk，确定性差值 -1.32 bpk）、Bloom-12（12.00 bpk，-3.36 bpk）与 HashSet（749.15 bpk），且保持 0% 假阴性与 0.378% FPR；但在纯 Python 标量实现下其查询延迟（2.34 µs/q）显著高于 Xor-8（0.65 µs/q, t=+131.06）与 Bloom-12（0.84 µs/q, t=+112.19）。官方结论：有条件成立。

## 探索性研发假设与结论

- **核心假设**：带状 GF(2) 线性系统构建的 Ribbon-8 静态过滤器能在保持 <0.5% FPR 与 0% 假阴性的前提下，在空间开销（bits/key）上显著优于 Xor-8、Bloom-12 与 HashSet，但在非 SIMD 标量环境下查询延迟存在权衡。
- **失败判据**：若 Ribbon-8 空间开销未低于 Xor-8/Bloom-12，或任一种子出现 >0% 假阴性、或平均 FPR ≥ 0.5%，则假设不成立或需降级。
- **官方结论**：**有条件成立**

## V0–V3 迭代记录

- **V0**：完成历史 1,184 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）综合评 NEEDS_FIX：核验 GF(2) 带状高斯消元与 0% 假阴性正确、图表清晰；指出零方差确定性空间差值使用 `-1e9` 哨兵 t 值不够规范，docstring 中负样本数与 Bloom 参数有细微偏差，且存在未使用局部变量。
- **V3**：将目录规范归位至仓库根目录；对零方差确定性指标输出 `t_stat: null, deterministic: true` 取代 `-1e9` 哨兵，修正 docstring 为 12.0 bpk/k=8 与 8,000 负样本并清理冗余变量，重跑 12 种子实验复验通过。

## 权威参考资料

- [Dillinger, P. C. & Walzer, S. (2021) — Ribbon Filter: Practically Smaller than Bloom and Xor, arXiv:2103.02515](https://arxiv.org/abs/2103.02515)
- [Graf, T. M. & Lemire, D. (2020) — Xor Filters: Faster and Smaller Than Bloom and Cuckoo Filters, ACM JEA](https://arxiv.org/abs/1912.08258)
- [Bloom, B. H. (1970) — Space/Time Trade-offs in Hash Coding with Allowable Errors, CACM](https://doi.org/10.1145/362686.362692)
