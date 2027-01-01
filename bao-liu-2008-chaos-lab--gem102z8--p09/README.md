# Bao-Liu (2008) 三维超混沌/混沌吸引子 RK4 与 Benettin 李雅普诺夫实验室

- **批次编号**：`20270102-gem-102z8`（`P09` / `gem102z8`）
- **项目目录**：`bao-liu-2008-chaos-lab--gem102z8--p09`
- **分类**：`A` — 视觉艺术与物理数学仿真
- **入口文件**：`index.html`
- **独立评审数**：1
- **当前阶段**：`V3`（已完成）
## 项目简介

交互式三维非线性动力学实验室，采用四阶 Runge-Kutta (RK4) 积分与 Benettin 切向量重归一化法研究 Bao-Liu (2008) 混沌系统（a=20, b=4），支持实时 3D 旋转投影、相空间剖面与参数 c 扫描（Python 独立核验 c=11/12/14 时 λ₁ = +1.60466 / +1.59558 / +1.01801）。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,616 项目零重叠查重与 3 份真实权威参照锚定。
- **V1（核心实现）**：实现完整可运行交付物与可复现验证脚本/自测集。
- **V2（独立评审）**：由 1 名独立只读子智能体逐行核查代码与结果。
- **V3（修复与复验）**：根据独立评审（Reviewer-A）在前端与验证脚本的 Benettin 重归一化路径中加入 max(dist, 1e-15) 下界保护，防止切向量退化时出现除零或 log(0) 异常。

## 运行与复验方式

```bash
python3 verify_bao_liu.py
```

## 权威参照（References）

- [Bao, B. C. & Liu, Z. (2008): A hyperchaotic attractor coined from chaotic Lü system (Chinese Physics B)](https://doi.org/10.1088/1674-1056/17/11/015)
- [Benettin, G. et al. (1980): Lyapunov Characteristic Exponents for Smooth Dynamical Systems (Meccanica)](https://doi.org/10.1007/BF02128236)
- [Strogatz, S. H. (2015): Nonlinear Dynamics and Chaos (2nd ed., Westview Press)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos)
