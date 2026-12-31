# FitzHugh-Nagumo (FHN) 可兴奋神经膜电位二维相平面动力学实验室

- **项目编号**：`fitzhugh-nagumo-excitable-phase-lab--gem80c5--p09`（批次 `20270101-gem-80c5` / 槽位 `P09`）
- **类别**：Category A | **探索项目**：否 | **真实需求证据**：否 | **独立评审数**：1
- **入口文件**：`index.html / verify_fhn.py`

## 项目简介
交互式 FitzHugh-Nagumo 神经元动力学相平面与时域波形工作室（RK4 积分器），实时绘制三次/线性零倾线、平衡点 Jacobian 迹与行列式稳定性判定（稳态 vs 极限环 Hopf 分岔）及对应 Python 数值校验器。

## V0–V3 迭代与复验记录
- **V0**：完成立项登记、需求/文献对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并完成首轮自动化测试与基准运行。
- **V2**：组织独立子智能体评审（共 1 名评审员）。
- **V3**：Reviewer-A 审阅结论 PASS_WITH_MINOR → V3 复跑 verify_fhn.py 验证 I=0.00 (tr=-0.5026 稳态)、I=0.50 (tr=+0.2882, amp=3.8225 极限环)、I=1.00 (tr=+0.7688, amp=3.8428 极限环) 及 Node VM 语法检查全过。

## 权威参照（≥ 3 项）
- [FitzHugh (1961) — Impulses and Physiological States in Theoretical Models of Nerve Membrane](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC1366333/)
- [Scholarpedia — FitzHugh-Nagumo Model (Izhikevich & FitzHugh)](http://www.scholarpedia.org/article/FitzHugh-Nagumo_model)
- [Strogatz — Nonlinear Dynamics and Chaos (Excitable Systems)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
