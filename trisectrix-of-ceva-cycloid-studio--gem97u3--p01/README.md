# Trisectrix of Ceva 切瓦三等分角线交互工作室

- **项目编号**：`trisectrix-of-ceva-cycloid-studio--gem97u3--p01`
- **所属批次**：`20270101-gem-97u3`（槽位 `P01`，分类 `A` · 经典曲线与平面代数微分几何交互工作室）
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：`V3 已完成`

## 核心摘要

交互式探索经典极坐标曲线 Trisectrix of Ceva r(θ)=a(1+2cos2θ)，实时对比解析曲率 κ(θ) 与中心差分数值曲率，并通过 Simpson 积分验证外环与内环极坐标积分面积之和 ½∫₀²π r²dθ = 3πa²（a=1.6 时相对误差 5.89e-16）。

## V0—V3 迭代记录

- **V0**：完成全历史 1,536 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行真实单元测试/基准实验。
- **V2**：完成 1 名独立只读子智能体逐行代码与实验复现评审。
- **V3**：响应独立评审（A）：在副标题明确标注 3πa² 为外环与内环极坐标积分面积之和 ½∫₀²π r²dθ，并增加自适应缩放 sc=Math.min(78, 290/(3*a)) 避免 a=1.6 时水平裁切；Node VM 复验通过。

## 权威参照（≥ 3 项）

- [MathCurve — Trisectrix of Ceva (Cycloid of Ceva)](https://mathcurve.com/courbes2d.gb/ceva/ceva.shtml)
- [Wolfram MathWorld — Cycloid of Ceva](https://mathworld.wolfram.com/CycloidofCeva.html)
- [J. Dennis Lawrence (1972), A Catalog of Special Plane Curves, Dover Publications](https://archive.org/details/catalogofspecial0000lawr)
