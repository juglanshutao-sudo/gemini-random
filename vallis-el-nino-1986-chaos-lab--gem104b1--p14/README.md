# Vallis (1986) 厄尔尼诺-南方涛动 (ENSO) 混沌吸引子实验室

- **项目 ID**：`vallis-el-nino-1986-chaos-lab--gem104b1--p14`
- **批次 / 槽位**：`20270102-gem-104b1` / `P14`
- **分类**：A · 交互几何与数学可视化
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目简介

交互式 Vallis (1986) Lorenz 型三变量海气耦合混沌吸引子模拟器（配对 verify_vallis.py 执行 Benettin 最大 Lyapunov 指数验证：B=102 时 λ₁=+0.51647、B=115 时 λ₁=+0.45929、B=130 时 λ₁=+0.50745）；V3 修复前端方程退化至不动点的重大缺陷并引入自适应包围盒相空间投影。

## V0–V3 迭代与评审修复记录

- **V0**：完成全历史 1,648 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**：完成核心源码、自动化校验脚本与基准实验。
- **V2 独立评审**：独立评审 A（MAJOR_FIX）：指出 index.html 的 deriv 使用未约化 (te-tw) 耦合项导致轨迹坍缩至不动点，与 verify_vallis.py 中验证通过的 Lorenz 型混沌方程不一致。
- **V3 修复与复验**：将 index.html 的 deriv 与界面公式统一为经 verify_vallis.py 验证的 Lorenz 型 Vallis 方程 (B*y-3*x, x*z-y, -x*y-z+1)，并升级为自适应包围盒 (x, z) 相空间投影；Node 验证 B=102 混沌吸引子 maxR=11.367。

## 权威参照（≥3）

- [Vallis, G. K. (1986) — El Niño: A Chaotic Dynamical System? (Science 232:243–245)](https://doi.org/10.1126/science.232.4747.243)
- [Vallis, G. K. (1988) — Conceptual Models of El Niño and the Southern Oscillation (JGR)](https://doi.org/10.1029/JC093iC11p13979)
- [Benettin et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://doi.org/10.1007/BF02128236)
