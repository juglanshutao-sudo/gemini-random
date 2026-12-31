# Chua's Circuit (1983) 双涡卷非线性电路混沌与 Lyapunov 实验室

- **项目 ID**：`chua-scroll-circuit-chaos-lab--gem56b8--p14`
- **批次号**：`20261231-gem-56b8`（槽位 `P14`）
- **分类**：A · 数学几何与非线性动力系统交互实验室
- **入口文件**：`index.html`
- **状态**：已完成（V3，独立评审 1 份）

## 项目摘要

经典蔡氏电路（Chua's Circuit，三段分段线性蔡氏二极管 h(x)=m₁x+0.5(m₀−m₁)(|x+1|−|x−1|)，β=28）双涡卷吸引子交互式 RK4 实验室与 Python Benettin Lyapunov 验证器，实测 α=15.2/15.6/16.0 时 λ₁=+0.14767/+0.41891/+0.14087。

## V0–V3 迭代记录

- **V0**：完成历史 880 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 1 名独立只读评审员代码与结果审查。
- **V3**：独立评审员 A 审查通过（PASS_WITH_MINOR），复验 3 组 α 参数的双涡卷轨迹与正最大 Lyapunov 指数完全一致（注明 Lyapunov 数值由配套 Python 验证器离线精确计算）。

## 权威参照（≥ 3 项）

- [Matsumoto, T. (1984) — A Chaotic Attractor from Chua's Circuit, IEEE Trans. Circuits and Systems 31(12)](https://doi.org/10.1109/TCS.1984.1085459)
- [Chua, L. O., Komuro, M. & Matsumoto, T. (1986) — The Double Scroll Family, IEEE Trans. Circuits and Systems 33(11)](https://doi.org/10.1109/TCS.1986.1085869)
- [Kennedy, M. P. (1993) — Three Steps to Chaos — Part II: A Chua's Circuit Primer, IEEE Trans. CAS-I 40(10)](https://doi.org/10.1109/81.246141)
