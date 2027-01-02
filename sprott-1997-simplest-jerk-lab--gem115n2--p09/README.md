# Sprott (1997) 最简混沌急动方程相空间与 Lyapunov 实验室

- **项目编号**：`sprott-1997-simplest-jerk-lab--gem115n2--p09`
- **所属批次**：`20270102-gem-115n2`（Slot `P09`）
- **类别**：E. 动力系统、混沌与数据结构引擎
- **阶段与状态**：`V3` · `已完成`
- **入口文件**：`index.html`
- **独立评审数**：1 名独立只读子智能体

## 项目摘要

基于 Sprott (1997) 最简耗散混沌急动方程 x''' + A x'' - (x')² + x = 0，结合 RK4 积分与 Benettin 重归一化实时绘制相空间并估算最大李雅普诺夫指数 λ₁（A=2.017 时 λ₁=+0.06099，A=2.040 时 λ₁=+0.02906）。

## 复现与验证

```bash
python3 verify_sprott_jerk.py
```

## 迭代记录（V0—V3）

- **V0**：完成历史 1,824 个项目零重叠查重并在 `lab/coordination` 分支完成第 115 批登记。
- **V1**：完成核心可运行实现、单元测试/自检脚本及探索项目 12 种子对照实验与基准图表生成。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：根据独立评审 A 意见：将 A=2.040 按钮标签由「周期倍化 (2.040)」更正为符合数值实测（λ₁=+0.02906>0）的「弱混沌态 (2.040)」，并在 simulateSprott 中加入非有限数/零距离中断保护，完成 Python 与 Node 双端复验。

## 权威参照（≥3）

- [Sprott, J. C. (1997) — Simplest dissipative chaotic flow, Physics Letters A 228(4-5): 271–274](https://doi.org/10.1016/S0375-9601(97)00088-1)
- [Sprott, J. C. (1997) — Some simple chaotic jerk functions, American Journal of Physics 65(6): 537–543](https://doi.org/10.1119/1.18585)
- [Benettin, G. et al. (1980) — Lyapunov characteristic exponents for smooth dynamical systems, Meccanica 15: 9–20](https://doi.org/10.1007/BF02128236)
