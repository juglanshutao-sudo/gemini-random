# Comb Sort (gap=1.3) vs Cocktail Shaker、Bubble 与 Insertion Sort 探索实验

- **项目编号**：`combsort-vs-cocktail-bubble-insertion-lab--gem57c9--p13`（批次 `20261231-gem-57c9` · 槽位 `P13`）
- **分类**：D · 探索研发与多基线统计基准实验
- **阶段与状态**：`V3` · 已完成
- **独立评审**：3 名独立只读子智能体评审完成
- **官方结论标签**：`成立`

## 简介

在 3 类数组工况（Random、Turtle-Heavy 尾部乌龟逆序、Nearly-Sorted 2% 扰动）× N=600 × 12 种子上对比 Comb Sort（收缩因子 1.3）、Cocktail Shaker、Bubble 与 Insertion Sort（100% 排序正确性校验）。官方结论：成立（Random 上 CombSort 11790.1 较 Bubble 178020.7 减少 93.4%；Turtle-Heavy 上 CombSort 11290.9 较 Cocktail 92129.0 减少 87.7%；Nearly-Sorted 上 Insertion 610.8 大幅领先 CombSort 10642.0）。

## 核心说明与复现

- 官方结论：**成立**（`N=600`, 12 种子, `df=11, t_crit=2.201`）。
- 关键实测（均值比较次数）：
  - `Random`：CombSort `11790.1` vs Insertion `89390.7` vs Cocktail `119468.3` vs Bubble `178020.7`。
  - `Turtle-Heavy`：CombSort `11290.9` vs Insertion `48596.0` vs Cocktail `92129.0`（确定性 `std=0`）vs Bubble `179531.2`。
  - `Nearly-Sorted`：Insertion `610.8` ≪ Cocktail `1231.9` ≈ Bubble `1234.3` ≪ CombSort `10642.0`（确定性 `std=0`）。
- 复现命令：`python3 experiment.py`

## 迭代记录（V0 → V3）

- **V0**：完成历史 896 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：完成 3 名独立只读评审员审阅。
- **V3**：采纳独立评审员 A/B/C 意见：将对数坐标柱顶数值标签位置修正为 `(mean + std) * 1.09` 消除 Nearly-Sorted 误差棒碰撞，并说明 Turtle-Heavy 下 Cocktail（92,129）与 Nearly-Sorted 下 CombSort（10,642）因固定步长/确定性边界呈现零方差（`std=0`）；复跑 12 种子并视觉复验图表通过。

## 参考资料

- [Lacey, S. & Box, R. (1991) — A Fast Easy Sort (Comb Sort), BYTE Magazine 16(4)](https://en.wikipedia.org/wiki/Comb_sort)
- [Knuth, D. E. (1998) — The Art of Computer Programming, Vol. 3: Sorting and Searching (2nd ed.)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Dobosiewicz, W. (1980) — An efficient variation of bubble sort, Information Processing Letters 11(1)](https://doi.org/10.1016/0020-0190(80)90022-8)
