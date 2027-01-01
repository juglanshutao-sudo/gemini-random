# Qi (2008) 四维三次交叉项强混沌/超混沌系统相空间实验室

- **项目 ID**：`qi-4d-hyperchaos-2008-lab--gem95s1--p14`
- **批次号**：`20270101-gem-95s1`（槽位 `P14`）
- **类别**：`A` — 代数曲线、经典几何与混沌动力学交互实验室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）

## 项目简介

Qi et al. (2008) 四维三次交叉乘积自治动力系统交互式 4D→2D 相空间投影与 Benettin 最大 Lyapunov 指数验证脚本（verify_qi_4d.py）：实测 b=24/20/22 三组预设均验证强四维混沌与耗散有界性（b=24: λ₁=+8.72080, div=-47；b=20: λ₁=+4.40408, div=-51；b=22: λ₁=+10.03411, div=-49）；说明单向量 Benettin 仅验证 λ₁>0 强混沌，完整超混沌谱（λ₂>0）需多向量 Gram-Schmidt 正交化与特定参数窗口。

## 独立评审与 V3 复验记录

响应独立评审 Reviewer-B：V3 在 verify_qi_4d.py 中添加零距离保护，并在代码注释与文档中诚实界定单向量 Benettin 验证的是强四维混沌（λ₁=+4.40..+10.03），避免将 λ₂ 未独立测量的预设过度宣称为已证超混沌。

## 权威参照（≥ 3 项）

- [G. Qi et al., A Four-Dimensional Autonomous Hyperchaotic System with Cubic Cross-Product Terms (Chaos, Solitons & Fractals, 2008)](https://www.sciencedirect.com/science/article/abs/pii/S0960077906008654)
- [A. Wolf et al., Determining Lyapunov Exponents from a Time Series (Physica D, 1985)](https://www.sciencedirect.com/science/article/pii/0167278985900119)
- [G. Chen & T. Ueta, Yet Another Chaotic Attractor (Int. J. Bifurcation and Chaos, 1999)](https://www.worldscientific.com/doi/10.1142/S0218127499001024)
