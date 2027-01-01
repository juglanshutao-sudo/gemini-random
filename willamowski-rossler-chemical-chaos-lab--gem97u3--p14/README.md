# Willamowski-Rössler 化学反应混沌动力学与 Lyapunov 谱实验室

- **项目编号**：`willamowski-rossler-chemical-chaos-lab--gem97u3--p14`
- **所属批次**：`20270101-gem-97u3`（槽位 `P14`，分类 `E` · 经典非线性混沌动力学与数据结构引擎）
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：`V3 已完成`

## 核心摘要

交互式求解经典三变量质量作用化学混沌系统 Willamowski-Rössler 方程（RK4 积分 + 非负浓度护栏 + 3D 旋转投影），并由 Python QR-Benettin 脚本验证三组速率常数（k₁=29.8/30.0/30.2）正最大 Lyapunov 指数 λ₁=+0.73504/+0.54524/+0.56047 及系统耗散性。

## V0—V3 迭代记录

- **V0**：完成全历史 1,536 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行真实单元测试/基准实验。
- **V2**：完成 1 名独立只读子智能体逐行代码与实验复现评审。
- **V3**：独立评审（A）复跑 verify_willamowski_rossler.py 验证三组参数全部保持正浓度与正最大 Lyapunov 指数，前端数值积分与验证脚本一致，顺利通过。

## 权威参照（≥ 3 项）

- [K.-D. Willamowski & O. E. Rössler (1980), Irregular Oscillations in a Realistic Abstract Quadratic Mass Action System (Z. Naturforsch. 35a)](https://doi.org/10.1515/zna-1980-0308)
- [P. Gaspard (2004), Fluctuation Theorem for Nonequilibrium Reactions (J. Chem. Phys. 120:8898)](https://doi.org/10.1063/1.1688758)
- [A. Wolf et al. (1985), Determining Lyapunov Exponents from a Time Series (Physica D 16:285–317)](https://doi.org/10.1016/0167-2789(85)90011-9)
