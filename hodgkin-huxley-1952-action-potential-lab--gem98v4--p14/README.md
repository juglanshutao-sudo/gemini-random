# Hodgkin-Huxley (1952) 枪乌贼巨轴突动作电位门控动力学实验室

- **项目编号**：`hodgkin-huxley-1952-action-potential-lab--gem98v4--p14`（批次 `20270101-gem-98v4` / 槽位 `P14`）
- **类别**：`A` — 数学几何与动力学可视化
- **入口文件**：`index.html`
- **独立评审人数**：1 名（只读子智能体独立审查）
- **当前阶段**：`V3`（已完成并复验）

## 简介与核心结果

忠实复现 Hodgkin & Huxley (1952) 四维非线性 ODE（V, m, h, n）与 0/0 可去奇点极限保护的神经电生理交互实验室，配套 RK4 验证脚本 verify_hh.py，实时呈现静息电位、阈值全或无点火、不应期、相平面 (V, n) 轨线与钠钾电导脉冲。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史 1,552 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**：组织 1 名独立只读子智能体逐行审查源码、边界条件与实验设计。
- **V3**：独立只读评审 #1（Reviewer A）运行 verify_hh.py 复验静息电位 -65 mV、超阈刺激动作电位峰值 >+30 mV 及门控变量边界，确认模型参数与 1952 原论文一致（PASS）。

## 真实权威参照

- [A. L. Hodgkin & A. F. Huxley (1952), A quantitative description of membrane current and its application to conduction and excitation in nerve, J. Physiol.](https://doi.org/10.1113/jphysiol.1952.sp004764)
- [W. Gerstner et al., Neuronal Dynamics — Ch. 2 Hodgkin-Huxley Model](https://neuronaldynamics.epfl.ch/online/Ch2.S2.html)
- [Wikipedia: Hodgkin–Huxley model](https://en.wikipedia.org/wiki/Hodgkin%E2%80%93Huxley_model)
