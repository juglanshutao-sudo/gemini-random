# 阿诺德猫映射 (Arnold's Cat Map) 环面遍历混沌与庞加莱复现实验室

- **项目编号**：`arnold-cat-map-ergodic-chaos-lab--gem89l4--p14`（Batch `20270101-gem-89l4` / 槽位 `P14`）
- **类别**：E — 动力系统与非线性混沌可视化
- **当前阶段**：`V3`（已完成，独立评审：1 名）
- **入口文件**：`index.html`

## 概述
保面积双曲环面自同构 (2x+y, x+y) mod N 交互式混沌混合与离散有限格点精确庞加莱复现演示，附带 Python 数值核验脚本：解析最大 Lyapunov 指数 ln((3+√5)/2)=0.96242365 与数值切空间法误差仅 2.21e-6，完整验证 N∈{16,32,64,100,128} 周期 T(N)={12,24,48,150,96}。V3 补充 period<=0 按钮安全守卫。

## 迭代记录（V0 → V3）
- **V0**：完成历史 1,408 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成核心实现与可复现验证脚本运行。
- **V2**：组织 1 名独立只读子智能体评审。
- **V3**：根据独立评审意见，在 btnHalf/btnFull 点击处理器中增加 if(period<=0) return 防护，避免异常模数下出现死循环或无效模运算，并通过 Node VM 与 Python 双重复验。

## 参考资料
- [Arnold, V. I. & Avez, A. (1968) — Ergodic Problems of Classical Mechanics (Benjamin, Arnold's Cat Map)](https://archive.org/details/ergodicproblemso0000arno)
- [Dyson, F. J. & Falk, H. (1992) — Period of a Discrete Cat Mapping, American Mathematical Monthly 99(7): 603-614](https://doi.org/10.1080/00029890.1992.11995900)
- [Devaney, R. L. (2003) — An Introduction to Chaotic Dynamical Systems (2nd Ed., Hyperbolic Toral Automorphisms)](https://www.routledge.com/An-Introduction-to-Chaotic-Dynamical-Systems/Devaney/p/book/9780813340852)
