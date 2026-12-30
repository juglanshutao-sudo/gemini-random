# Hilbert & Moore Space-Filling Curve Locality Studio

- **项目编号**：`hilbert-moore-spacefilling-studio--gem15b4--p02`（批次 `20261230-gem-15b4` / 槽位 `P02`）
- **分类**：A · 生成艺术与视觉实验室
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介
Interactive 2D space-filling curve laboratory comparing Hilbert, closed-loop Moore, and Z-order (Morton) curves up to order 6 with step-by-step playback, manual slider scrubbing, closed-loop wrap-around edge rendering for Moore, and live 2D locality jump statistics.

## V0–V3 迭代摘要
- **V0**：零重叠查重（对比 224 个历史项目）并在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型并通过初始单元测试/语法检查。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：Added stopAnim() on manual curve/order/progress slider input to prevent animation fighting user scrubbing, and rendered/measured the closed-loop wrap-around edge for Moore curves.

## 权威参考
- [Hilbert, D. (1891) Über die stetige Abbildung einer Linie auf ein Flächenstück — Math. Annalen](https://doi.org/10.1007/BF01199431)
- [Moore, E. H. (1900) On Certain Crinkly Curves — Trans. Amer. Math. Soc.](https://doi.org/10.2307/1986405)
- [Sagan, H. (1994) Space-Filling Curves — Springer Universitext](https://doi.org/10.1007/978-1-4612-0871-6)
