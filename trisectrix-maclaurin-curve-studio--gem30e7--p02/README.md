# 麦克劳林三等分角线（Trisectrix of Maclaurin）极坐标与三等分角工作室

- **项目编号**: `trisectrix-maclaurin-curve-studio--gem30e7--p02`
- **所属批次**: `20261230-gem-30e7` (`P02`)
- **类别**: `A` — 经典平面曲线与解析几何交互工作室
- **入口文件**: `index.html`
- **探索研发项目**: `否 (1 名独立评审)`
- **真实需求证据**: `否`

## 简介

交互式可视化麦克劳林三等分角线 y²(a+x)=x²(3a-x)（极坐标 r=2a·sin(3θ)/sin(2θ)），动态演示自 A(2a,0) 引出倾角 α=3θ 的射线交曲线于 P 后 ∠XOP=α/3 的精确三等分角几何构造，并数值复核闭环面积 3√3·a²。

## 迭代与独立评审复验（V0–V3）

- **V0**: 零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**: 实现核心程序与验证脚本/基准测试并完成首轮运行验证。
- **V2**: 组织 1 名独立只读子智能体执行代码、安全性与方法学审计。
- **V3**: 独立评审员 #1 PASS：极坐标恒等式、参数方程、∠XAP/∠XOP=3 几何三等分性质与闭环面积 3√3·a² 辛普森积分（误差 2.78e-09）全部通过验证。

## 权威参考资料

- [MacTutor History of Mathematics: Trisectrix of Maclaurin](https://mathshistory.st-andrews.ac.uk/Curves/Trisectrix/)
- [Wolfram MathWorld: Maclaurin Trisectrix](https://mathworld.wolfram.com/MaclaurinTrisectrix.html)
- [Wikipedia: Trisectrix of Maclaurin](https://en.wikipedia.org/wiki/Trisectrix_of_Maclaurin)
