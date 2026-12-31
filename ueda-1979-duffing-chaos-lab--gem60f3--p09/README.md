# Ueda (1979) Japanese Attractor 强迫杜芬混沌振子与庞加莱截面实验室

- **项目编号**：`ueda-1979-duffing-chaos-lab--gem60f3--p09`（20261231-gem-60f3 · P09）
- **所属类别**：E · 经典混沌动力系统与相空间可视化实验室
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：已完成（V3）

## 项目简介

基于 RK4 积分器实时仿真上田睆亮（Yoshisuke Ueda, 1979）经典强迫杜芬方程 ẍ + kẋ + x³ = B cos(t)（k=0.05），支持相空间轨线与频闪庞加莱截面同步渲染，并通过独立 Python 校验器 `verify_ueda.py` 实测最大李雅普诺夫指数 λ₁（B=7.5 时 +0.09768、B=7.0 时 +0.11423、B=8.0 时 +0.11001）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 944 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、自测/基准脚本与首轮验证。
- **V2（独立评审）**：独立评审员 A 评定 PASS：`verify_ueda.py` 实测三组驱动幅值 B=7.0/7.5/8.0 均呈现正最大李雅普诺夫指数 λ₁ > 0 且轨线有界（maxR ≈ 6.22–6.67），RK4 步长与庞加莱采样周期 2π 精确对齐。
- **V3（修复复验）**：复跑 `verify_ueda.py` 复验三组参数 λ₁ 与有界性指标一致，完成 V3 归档。

## 复验结果

运行 `python3 verify_ueda.py` 实测：B=7.5 (`λ₁=+0.09768, maxR=6.338`)、B=7.0 (`+0.11423, 6.220`)、B=8.0 (`+0.11001, 6.667`)。

## 权威参照（≥3）

- [Ueda, Y. (1979) — Randomly Transitional Phenomena in the System Governed by Duffing's Equation, J. Stat. Phys. 20(2):181–196](https://link.springer.com/article/10.1007/BF01011512)
- [Scholarpedia — Ueda Attractor (Yoshisuke Ueda)](http://www.scholarpedia.org/article/Ueda_attractor)
- [Strogatz, S. H. (2015) — Nonlinear Dynamics and Chaos, 2nd Ed., Westview Press](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
