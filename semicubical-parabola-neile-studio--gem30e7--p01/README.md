# 尼尔半立方抛物线（Semicubical Parabola）精确弧长与抛物线渐屈线工作室

- **项目编号**: `semicubical-parabola-neile-studio--gem30e7--p01`
- **所属批次**: `20261230-gem-30e7` (`P01`)
- **类别**: `A` — 经典平面曲线与解析几何交互工作室
- **入口文件**: `index.html`
- **探索研发项目**: `否 (1 名独立评审)`
- **真实需求证据**: `否`

## 简介

交互式探索历史上首条实现代数求长的曲线 y²=a·x³（William Neile 1657），实时比对解析弧长公式 (8/27a)[(1+9ax/4)^(3/2)-1] 与 200 步辛普森数值积分，并可视化其作为抛物线 y²=4p(x+2p)（p=4/27a）精确渐屈线与法线包络的几何构造。

## 迭代与独立评审复验（V0–V3）

- **V0**: 零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**: 实现核心程序与验证脚本/基准测试并完成首轮运行验证。
- **V2**: 组织 1 名独立只读子智能体执行代码、安全性与方法学审计。
- **V3**: 独立评审员 #1 PASS：弧长公式、p=4/(27a) 渐屈线恒等式（机器精度误差 <=4.44e-16）、辛普森积分与无 innerHTML DOM 安全渲染全部通过验证。

## 权威参考资料

- [MacTutor History of Mathematics: Semicubical Parabola](https://mathshistory.st-andrews.ac.uk/Curves/Semicubical/)
- [Wolfram MathWorld: Semicubical Parabola](https://mathworld.wolfram.com/SemicubicalParabola.html)
- [Wikipedia: Semicubical parabola & Evolute of a parabola](https://en.wikipedia.org/wiki/Semicubical_parabola)
