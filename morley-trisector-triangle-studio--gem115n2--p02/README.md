# Morley's Miracle 莫雷角三等分正三角形交互工作室

- **项目编号**：`morley-trisector-triangle-studio--gem115n2--p02`
- **所属批次**：`20270102-gem-115n2`（Slot `P02`）
- **类别**：A. 数学与解析几何交互工作室
- **阶段与状态**：`V3` · `已完成`
- **入口文件**：`index.html`
- **独立评审数**：1 名独立只读子智能体

## 项目摘要

实时计算任意三角形三内角相邻三等分线交点 P, Q, R，验证莫雷正三角形边长公式 s = 8R·sin(A/3)sin(B/3)sin(C/3)，Node 复验最大相对误差 3.17e-16，具备平行射线与退化三角形防护。

## 复现与验证

```bash
Node VM 校验 computeMorley 与 intersectRays 平行/退化边界
```

## 迭代记录（V0—V3）

- **V0**：完成历史 1,824 个项目零重叠查重并在 `lab/coordination` 分支完成第 115 批登记。
- **V1**：完成核心可运行实现、单元测试/自检脚本及探索项目 12 种子对照实验与基准图表生成。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：根据独立评审 A 意见：在 intersectRays 中加入 |det|<1e-12 平行射线保护，在 computeMorley 中加入 area<=1e-12 退化三角形保护，并完成 Node VM 复验（最大相对误差 3.17e-16）。

## 权威参照（≥3）

- [Conway, J. H. (2014) — On Morley's Trisector Theorem, The Mathematical Intelligencer 36(3): 3](https://doi.org/10.1007/s00283-014-9463-3)
- [Wolfram MathWorld — Morley's Theorem](https://mathworld.wolfram.com/MorleysTheorem.html)
- [Wikipedia — Morley's trisector theorem](https://en.wikipedia.org/wiki/Morley%27s_trisector_theorem)
