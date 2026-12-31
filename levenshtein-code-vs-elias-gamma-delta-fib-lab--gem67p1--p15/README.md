# Levenshtein (1968) 通用码 vs Elias Gamma / Delta / Fibonacci 12 种子探索实验

- **项目编号**：`levenshtein-code-vs-elias-gamma-delta-fib-lab--gem67p1--p15`（20261231-gem-67p1 / P15）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成，独立评审：3 名）

**官方实验结论**：`部分成立`

## 项目简介

在 12 组独立随机种子（6761..6772，N=4,000）的 3 类正整数分布上对比 Levenshtein 通用前缀码与 Elias Gamma、Elias Delta 及 Fibonacci（Zeckendorf）码的均码长（bits/int，全量 100% 无损往返校验）。实测 Levenshtein 仅在 small_geometric 胜出（2.188 vs 2.267/2.652/2.820），在 zipf_heavy_tail 输给 EliasGamma（2.265 vs 2.222），在 large_uniform 输给 EliasDelta（35.039 vs 31.039，确定性差值 +4.0 bits）与 Fibonacci（33.726）。官方结论：部分成立。

## 实测验证指标

- `small_geometric`: Levenshtein `2.188` vs EliasGamma `2.267` / EliasDelta `2.652` / Fibonacci `2.820`
- `zipf_heavy_tail`: Levenshtein `2.265` vs EliasGamma `2.222` / EliasDelta `2.481` / Fibonacci `2.812`
- `large_uniform`: Levenshtein `35.039` vs EliasGamma `45.078` / EliasDelta `31.039` / Fibonacci `33.726`
- **官方结论**：`部分成立`

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,056 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）交叉评审：评审员 C 评 PASS，评审员 A/B 评 PASS_WITH_MINOR，确认 12 种子无损编解码与配对 t 检验完全一致；建议在 fibonacci_encode_int 中动态扩展 _FIBS 支持超大整数、解码器拒绝缺少 '11' 终止符的截断码流，并澄清 Pareto 尾部指数 α=1.4（PDF ∝ x^-2.4）。
- **V3**：补齐 _FIBS 动态扩展、截断码流 ValueError 拒绝与 Pareto 参数文档澄清，重跑 12 种子实验及 2^40 大整数/截断流回归测试全过，结论保持「部分成立」。

## 权威参考资料

- [Levenshtein, V. I. (1968) — On the Redundancy and Delay of Decodable Coding of Natural Numbers, Systems Theory Research 20, 149–155](https://en.wikipedia.org/wiki/Levenshtein_coding)
- [Elias, P. (1975) — Universal Codeword Sets and Representations of the Integers, IEEE Trans. Information Theory 21(2), 194–203](https://doi.org/10.1109/TIT.1975.1055349)
- [Fraenkel, A. S. & Klein, S. T. (1996) — Robust Universal Complete Codes for Transmission and Compression, Discrete Applied Mathematics 64(1), 31–55](https://doi.org/10.1016/0166-218X(93)00116-H)
