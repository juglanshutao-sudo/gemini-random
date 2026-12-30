# Cassini 卵形线族与 Bernoulli 双纽线几何拓扑工作室

- **项目 ID**：`cassini-ovals-lemniscate-studio--gem21b8--p02`
- **所属批次**：`20261230-gem-21b8`（槽位 `P02`）
- **分类**：A — 分形几何与交互可视化
- **定位与评审**：标准独立研发项目（1 名独立评审）
- **入口文件**：`index.html`

## 项目简介

交互式 Cassini 卵形线族（|PF1|·|PF2|=b²）几何拓扑实验室，动态呈现单连通凸卵形、花生凹形、Bernoulli 双纽线临界态（b=a）及双分离卵形四类相变，并实时显示焦点距积不变量。

## 运行与验证

在浏览器打开 `index.html` 即可交互体验。

## V0–V3 迭代记录

- **V0**：完成历史 320 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-21b8。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1 对极坐标隐式解进行高精度抽样核验，|PF1|·|PF2|=b² 最大绝对误差 2.31e-11，临界双纽线拓扑切换准确，Node.js 语法校验 PASS。
- **V3**：保持经数值验证的等值线族渲染与焦点不变量探针，完成元数据与目录归档。

## 权威参照

- [Wolfram MathWorld — Cassini Ovals](https://mathworld.wolfram.com/CassiniOvals.html)
- [MacTutor History of Mathematics — Cassini Ovals](https://mathshistory.st-andrews.ac.uk/Curves/Cassinian/)
- [Wolfram MathWorld — Lemniscate of Bernoulli](https://mathworld.wolfram.com/Lemniscate.html)
