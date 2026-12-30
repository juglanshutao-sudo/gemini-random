# 蜗牛线（Cochleoid）超越曲线几何工作室

- **项目编号**：`cochleoid-transcendental-curve-studio--gem42m9--p01`（批次 `20261231-gem-42m9` / 槽位 `P01`）
- **分类**：`A` — 交互式数学几何与动力学实验室
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否

## 项目简介

交互式渲染极坐标超越曲线 r(θ)=a·sin(θ)/θ，精确处理 θ→0 可去奇点、切圆 (a/2,0) 及过原点多重回环，V3 按独立评审修复隐式残差校验 |(x²+y²)θ-ay|。

## V0–V3 迭代与评审修复记录

- **V0**：历史全库 656 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成可运行实现、单元测试/数值验证与基准实验。
- **V2**：接受 1 名独立只读子智能体评审。
- **V3**：根据 Reviewer #1 意见移除未使用变量 lhs，将同义反复的极坐标残差替换为真实隐式方程残差 |(x²+y²)θ-ay|。

## 权威参考资料

- [MacTutor History of Mathematics — Cochleoid](https://mathshistory.st-andrews.ac.uk/Curves/Cochleoid/)
- [Wolfram MathWorld — Cochleoid](https://mathworld.wolfram.com/Cochleoid.html)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves](https://store.doverpublications.com/0486602885.html)
