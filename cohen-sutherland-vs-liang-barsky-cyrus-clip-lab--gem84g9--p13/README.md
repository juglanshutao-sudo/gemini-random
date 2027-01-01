# Cohen-Sutherland vs Liang-Barsky vs Cyrus-Beck 二维线段裁剪探索评测

- **项目编号**：`cohen-sutherland-vs-liang-barsky-cyrus-clip-lab--gem84g9--p13`
- **所属批次**：`20270101-gem-84g9`（槽位 `P13`，类别 `D`）
- **探索研发**：是 | **真实需求证据**：否 | **独立评审数**：3
- **官方实验结论**：`成立`
- **入口文件**：`experiment.py / results.json / benchmark_plot.png`

## 简介

12 种子（每场景 12,000 条线段：90% 平凡拒绝、90% 平凡接受、重度双边穿越，最大端点误差 4.44e-13）二维矩形裁剪算法多基线对照实验，官方结论「成立」：V3 消除内部闭包开销后，Cohen-Sutherland 凭借位运算区域码在平凡拒绝（2.95 vs LB 3.10 / CB 3.55 ms, t=6.36 / 15.29）与平凡接受（2.63 vs LB 4.38 / CB 5.62 ms, t=6.93 / 47.89）双双显著领先；而在重度双边穿越场景下，参数化 Liang-Barsky（4.13 ms）显著快于 Cohen-Sutherland（6.85 ms, t=23.13）与 Cyrus-Beck（5.52 ms, t=13.90）。

## 运行与验证

运行 `python3 experiment.py` 复现 12 种子统计、`results.json` 与 `benchmark_plot.png`。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并运行首轮自动化测试/基准实验。
- **V2**：完成 3 名独立评审审查并形成结构化缺陷清单。
- **V3**：三名独立评审（Reviewer-A/B/C）中 Reviewer-C 指出 `cohen_sutherland` 内嵌 `def code()` 引入每调用闭包分配干扰，并建议增加零分母防护、边界/角点退化测试及 `cb_minus_cs` 检验 → V3 提升 `_outcode` 至模块级并补齐全部检验后，平凡拒绝与平凡接受均由 Cohen-Sutherland 显著胜出，官方结论经实证更新为「成立」。

## 参考资料

- [Liang & Barsky (1984) — A New Concept and Method for Line Clipping (ACM TOG)](https://dl.acm.org/doi/10.1145/357332.357333)
- [Cyrus & Beck (1978) — Generalized Two- and Three-Dimensional Clipping (Computers & Graphics)](https://doi.org/10.1016/0097-8493(78)90021-3)
- [Foley, van Dam, Feiner & Hughes — Computer Graphics: Principles and Practice](https://dl.acm.org/doi/book/10.5555/21506)
