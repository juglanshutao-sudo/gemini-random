# 加权蓄水池抽样 A-ExpJ vs A-Res / A-Chao / Two-Pass 吞吐与随机数开销对比实验

- **项目编号**：`weighted-reservoir-achao-vs-efraimidis-alias-lab--gem91n6--p12`（批次 `20270101-gem-91n6` · 槽位 `P12`）
- **分类**：`D` — 探索性算法与系统基准实验
- **迭代状态**：`V3` 已完成（独立评审数：`3`）
- **官方实验结论**：`有条件成立`（12 种子配对 t 检验，`df=11, t_crit=2.201`）

## 简介与核心结果

12 种子配对 t 检验（df=11, N=30000, k=64）：单趟流式算法 A-ExpJ (1.285 ms, RNG 863.2 次) 显著快于 A-Res (6.380 ms, t=-7.14) 与 A-Chao (5.421 ms, t=-6.81)，且 RNG 调用大幅低于 A-Res (30000 次)；与离线 Two-Pass (1.614 ms) 耗时无显著差异，官方结论：有条件成立。

## 快速运行

- 入口文件：`experiment.py`
- 运行方式：`python3 experiment.py`

## V0–V3 迭代与独立评审修复

- **V0**：完成历史批次去重登记与权威参照调研。
- **V1**：完成核心功能实现、单元测试/验证器/12 种子基准实验。
- **V2**：由 3 名独立只读子智能体执行代码与实验审查。
- **V3**：根据 3 名独立评审修复 paired_t() 在零方差负均值差时的符号分支并增加 deterministic 标记；在 README 中诚实注明离线对照基线采用精确两趟加权抽样（Two-Pass）而非有放回 Alias Table。

## 权威参照（References）

- [P. S. Efraimidis & P. G. Spirakis, Weighted Random Sampling with a Reservoir (IPL, 2006)](https://www.sciencedirect.com/science/article/pii/S002001900500298X)
- [M. T. Chao, A General Purpose Unequal Probability Sampling Plan (Biometrika, 1982)](https://academic.oup.com/biomet/article-abstract/69/3/653/222238)
- [J. S. Vitter, Random Sampling with a Reservoir (ACM TOMS, 1985)](https://dl.acm.org/doi/10.1145/3147.3165)
