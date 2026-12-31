# Gerono 双纽线 (Lemniscate of Gerono, x⁴ = a²(x²−y²)) 交互几何工作室

- **项目编号**: `lemniscate-of-gerono-quartic-studio--gem79b4--p01`
- **所属批次**: `20270101-gem-79b4` (`P01`, 类别 `A`)
- **探索研发**: 否 | **真实需求证据**: 否 | **独立评审数**: 1

## 项目简介
纯前端交互式 Gerono 四次代数双纽线解析几何实验室，支持参数 a 调节、曲率与切线可视化、Simpson 面积与解析公式 4a²/3 误差实时比对。

## 验证与运行方式
- 入口文件: `index.html`
- 验证命令: `Node.js VM 校验解析面积 4a²/3 与 Simpson 数值积分相对误差 < 1e-10`

## V2 独立评审与 V3 修复复验
Reviewer-A 审阅结论 PASS：参数化 x=a·sin(t), y=a·sin(t)cos(t)、曲率与解析面积 4a²/3 精确无误。

## 权威参照
- [MathWorld — Eight Curve (Lemniscate of Gerono)](https://mathworld.wolfram.com/EightCurve.html)
- [MacTutor History of Mathematics — Lemniscate of Gerono](https://mathshistory.st-andrews.ac.uk/Curves/Eight/)
- [Wikipedia — Lemniscate of Gerono](https://en.wikipedia.org/wiki/Lemniscate_of_Gerono)
