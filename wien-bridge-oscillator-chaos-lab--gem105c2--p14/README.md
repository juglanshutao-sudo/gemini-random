# Wien-Bridge 混沌非线性电路振荡器相空间与李雅普诺夫指数实验室

- **项目编号**: `wien-bridge-oscillator-chaos-lab--gem105c2--p14`
- **批次**: `20270102-gem-105c2`（槽位 `P14`）
- **分类**: E · 动力系统混沌与物理仿真
- **入口文件**: `index.html`
- **当前阶段**: V3（已完成，独立评审 1 名）

## 项目简介

基于 RK4 与 Benettin 重正化的无量纲 Wien-Bridge 非线性二极管混沌振荡器交互实验室，实时计算系统散度 (k-3)-c 与最大李雅普诺夫指数 λ₁，支持双涡卷混沌与极限环参数切换。

## V0—V3 迭代记录

1. **V0**: 完成全历史 1,664 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2**: 独立评审 A（PASS）：verify_wien.py 通过，微分方程与散度 (k-3)-c 数学准确，DOM 输出安全。
4. **V3**: 评审通过，复跑 verify_wien.py 确认 λ₁ > 0.06 混沌态。

## 权威参照（≥ 3 项）

- [Namajūnas, A. & Tamaševičius, A. (1995) — Modified Wien-Bridge Oscillator for Chaos (Electronics Letters)](https://doi.org/10.1049/el:19950261)
- [Morgül, Ö. (1995) — Wien Bridge Based RC Chaos Generator (Electronics Letters)](https://doi.org/10.1049/el:19951388)
- [Strogatz, S. H. — Nonlinear Dynamics and Chaos (MIT / Westview Reference)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
