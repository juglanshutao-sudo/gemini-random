# Edwards 曲线 (x²+y²=1+dx²y²) 统一群律与时钟群交互工作室

- **项目编号**：`edwards-curve-clock-group-studio--gem108f5--p01`
- **所属批次**：`20270102-gem-108f5`（P01 / 数学几何与动力学可视化）
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成 · 1 名独立评审）

## 项目简介

基于 Harold Edwards (2007) 与 Bernstein-Lange 统一加法公式的实平面 Edwards 曲线交互工作室，支持调节参数 d（d=0 退化为单位圆时钟群、d<0 保持完备无异常群律、d>0 呈现双曲渐近分支），实时演示 P+Q 与倍点运算并数值验证群律闭合残差。

## V0–V3 迭代摘要

- **V0**：全历史 1,712 项目零重叠立项、权威参照调研与技术规格冻结。
- **V1**：核心源码实现、单元测试/穷举验证或 12 种子实验运行与图表生成。
- **V2**：1 名独立只读子智能体评审，输出缺陷清单与修复意见。
- **V3**：经独立评审核验群律公式与边界保护（d∈[-4,0.95] 与分母奇异防护），补全项目文档与元数据。

## 权威参照

- [Harold M. Edwards (2007): A normal form for elliptic curves (Bulletin of the AMS)](https://doi.org/10.1090/S0273-0979-07-01153-6)
- [Bernstein & Lange (2007): Faster addition and doubling on elliptic curves (ASIACRYPT)](https://eprint.iacr.org/2007/286)
- [Wikipedia: Edwards curve](https://en.wikipedia.org/wiki/Edwards_curve)
