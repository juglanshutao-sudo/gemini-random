# Lorenz-96 (1996) 高维大气混沌与最大 Lyapunov 指数仿真实验室

- **项目 ID**: `lorenz96-atmospheric-chaos-lab--gem111i8--p14`
- **所属批次**: `20270102-gem-111i8`（槽位 `P14`，类别 `A · 解析几何与非线性动力学仿真`）
- **入口文件**: `index.html`
- **当前状态**: `已完成（V3）`｜**独立评审**: `1 名`

## 项目简介

交互式 Lorenz-96（N=8/16/40 环状耦合大气变量）非线性动力学与 Benettin 最大 Lyapunov 指数实验室，实时展示行波 Hovmöller 热图、相空间轨迹与发散指数收敛曲线。配套 verify_lorenz96.py 实证强迫项 F=6/8/12 下 λ₁=+1.05328/+1.46146/+2.47851、最大振幅 maxR=11.571/15.221/22.721。

## 运行方式

直接在现代浏览器中打开 `index.html` 即可交互运行（零外部构建依赖）。

## V0–V3 迭代与独立评审记录

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（A）直接给出 PASS：RK4 积分器、周期边界索引与 Benettin 切向量重归一化精度与 Python 校验脚本一致。
- **V3**: 保持代码与验证脚本一致，复跑 verify_lorenz96.py 全部通过。

## 权威参照（≥ 3 条）

- [Lorenz, E. N. (1996) — Predictability: A problem partly solved (ECMWF Seminar Proceedings)](https://www.ecmwf.int/en/elibrary/75462-predictability-problem-partly-solved)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for smooth dynamical systems (Meccanica, 15, 9–20)](https://doi.org/10.1007/BF02128236)
- [Karimi, A. & Paul, M. R. (2010) — Extensive chaos in the Lorenz-96 model (Chaos, 20, 043105)](https://doi.org/10.1063/1.3496397)
