# Inshi no Heya 4×4 因子房间拉丁方谜题实验室

- **项目编号**：`inshi-no-heya-4x4-product-rooms-puzzle-lab--gem108f5--p03`
- **所属批次**：`20270102-gem-108f5`（P03 / 逻辑谜题与组合验证）
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成 · 1 名独立评审）

## 项目简介

Nikoli 经典逻辑谜题 Inshi no Heya（因子房间）的 4×4 交互实验室与全状态 576 拉丁方穷举唯一解验证器（verify_inshi.py），内置 IH-1（循环拉丁方）与 IH-2（非循环拉丁方）两道独立唯一解关卡。

## V0–V3 迭代摘要

- **V0**：全历史 1,712 项目零重叠立项、权威参照调研与技术规格冻结。
- **V1**：核心源码实现、单元测试/穷举验证或 12 种子实验运行与图表生成。
- **V2**：1 名独立只读子智能体评审，输出缺陷清单与修复意见。
- **V3**：应用独立评审 MAJOR 修复：将与 IH-1 解相同的 IH-2 替换为独立非循环 4×4 唯一解关卡 ((1,3,4,2),(4,2,1,3),(2,4,3,1),(3,1,2,4)) 并增加不同解断言；为网页房间边界绘制 3px 白色粗外框与内部虚线，并改用安全 DOM API 渲染。

## 权威参照

- [Nikoli Official: Inshi no Heya (Factor Rooms) Rules](https://www.nikoli.co.jp/en/puzzles/inshi_no_heya/)
- [Wikipedia: Latin square](https://en.wikipedia.org/wiki/Latin_square)
- [OEIS A002860: Number of Latin squares of order n (n=4 -> 576)](https://oeis.org/A002860)
