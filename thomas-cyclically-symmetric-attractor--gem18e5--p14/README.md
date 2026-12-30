# Thomas 循环对称耗散吸引子与 Hopf 分岔实验室

- **项目 ID**：`thomas-cyclically-symmetric-attractor--gem18e5--p14`
- **所属批次**：`20261230-gem-18e5`（槽位 `P14`）
- **类别**：`F` — 数值物理与动力系统
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`

## 项目简介

基于 RK4 的 Thomas 循环对称吸引子（dx/dt=sin(y)-bx 等）交互分岔实验室，直观演示阻尼参数 b 从混沌（b<0.208）、极限环（0.208<b<0.329）到稳定不动点的演进，附 Python 数值核验脚本。

## 使用与验证

在浏览器中打开 `index.html` 调节阻尼参数 b 观察分岔相变；运行 `python3 verify_thomas.py` 执行混沌/极限环/不动点与 C3 对称核验。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 272 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-18e5。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #3（MINOR）：V1 预热步数仅 600 步（T=60）在弱耗散 b=0.18 附近不足以完全收敛至吸引子流形；分岔阈值标注不够精确；验证脚本未覆盖 b=0.25 极限环与 C3 对称性。
- **V3**：将前端预热步数增至 2500 步、加入 3D 有限值守卫、标注精确 Hopf/混沌分岔阈值（b_c≈0.208, b_H≈0.329），并在 verify_thomas.py 增补极限环振幅与 C3 对称核验；复测 PASS（chaos_max_div_b018=9.303, limit_cycle_amp_b025=2.352, fixed_point_step_b050=0.0, c3_symmetric=true）。

## 权威参照（≥3）

- [R. Thomas (1999) — Deterministic Chaos Seen in Terms of Feedback Circuits (IJBC)](https://www.worldscientific.com/doi/abs/10.1142/S0218127499001383)
- [Thomas' Cyclically Symmetric Attractor — Chaos & Bifurcation Reference](https://en.wikipedia.org/wiki/Thomas%27_cyclically_symmetric_attractor)
- [J. C. Sprott — Chaos and Time-Series Analysis (Oxford University Press)](https://sprott.physics.wisc.edu/chaostsa/)
