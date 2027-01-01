# Montgomery 约减 vs Barrett 约减 vs CPython 原生取模与 Shift-Add 模乘对比实验

- **项目编号**：`montgomery-vs-barrett-native-modmul-lab--gem92p7--p12`
- **批次号**：`20270101-gem-92p7`（槽位 `P12`）
- **分类**：D — 探索性算法与系统基准实验
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：3

## 项目概述与实测结果

12 种子配对 t 检验（df=11, 64/128/256-bit 奇模数, 20,000 次域内连续模乘）：256-bit 下域内 Montgomery (10.66 ms) 显著快于纯 Python Shift-Add (823.0 ms, t=-12.28)，但显著慢于 C 语言实现的 CPython 原生 (a*b)%m (7.64 ms, t=+4.33)，且相对 Barrett (11.95 ms, t=-1.87) 的均值优势未达显著性阈值；官方结论：部分成立。

## 探索实验官方结论

- **官方结论标签**：`部分成立`
- **独立评审数量**：3 名独立子智能体评审
- **实验数据与图表**：见同目录 `results.json` 与 `benchmark_plot.png`

## V0–V3 迭代记录

- **V0**：完成主题去重立项、真实参照调研与核心设计规格冻结。
- **V1**：实现完整可运行源码、自测/求解器/多种子基准实验并产出初始图表与数据。
- **V2**：组织 3 名独立子智能体评审，逐行核查算法保真度、安全边界与实验严谨性。
- **V3**：根据 3 名独立子智能体评审（3/3 NEEDS_FIX）修复 verdict 兜底分支（将错误回退有条件成立改为严格按实测输出部分成立/已否证）、将每轮样本量提升至 20,000 次降低抖动、在代码与 results.json 中透明标注域内摊销计时口径，并重跑实验与视觉复验新图表。

## 真实权威参照

- [P. L. Montgomery, Modular Multiplication Without Trial Division (Math. Comp., 1985)](https://www.ams.org/journals/mcom/1985-44-170/S0025-5718-1985-0777282-X/)
- [P. Barrett, Implementing the Rivest Shamir and Adleman Public Key Encryption Algorithm on a Standard Digital Signal Processor (CRYPTO 1986)](https://link.springer.com/chapter/10.1007/3-540-47721-7_24)
- [A. J. Menezes, P. C. van Oorschot, S. A. Vanstone, Handbook of Applied Cryptography, Ch. 14](https://cacr.uwaterloo.ca/hac/)
