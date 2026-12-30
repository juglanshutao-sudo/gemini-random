# 小波树（Wavelet Tree）O(log σ) Rank / Select / 区间第 k 小与范围计数引擎

- **项目 ID**：`wavelet-tree-rank-select-engine--gem28c5--p16`
- **所属批次**：`20261230-gem-28c5`（槽位 `P16`）
- **类别**：`D` — 高密度算法与数据结构交互式引擎
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`wavelet_tree.py`

## 简介

纯 Python 实现的简洁数据结构小波树（Wavelet Tree）查询引擎，支持 O(log σ) 复杂度的序列 rank、select、区间第 k 小（quantile）与区间小于等于计数（range_count_leq），并通过 1,900+ 随机差分查询与严格边界回归测试。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #2 MAJOR 已全量修复并复验：在 `range_count_leq` 补充严格 `0 <= l <= r <= self.n` 索引边界校验并新增越界异常回归测试（--self-test 1,900+ 查询全通过）。

## 快速运行与复现

```bash
python3 wavelet_tree.py --self-test
```

## 权威参照（≥ 3 个）

- [Grossi, R., Gupta, A., & Vitter, J. S. (2003). High-order entropy-compressed text indexes. SODA 2003.](https://dl.acm.org/doi/10.5555/644108.644250)
- [Navarro, G. (2014). Wavelet Trees for All. Journal of Discrete Algorithms, 25, 2-20.](https://doi.org/10.1016/j.jda.2013.07.004)
- [Wavelet Tree — Wikipedia](https://en.wikipedia.org/wiki/Wavelet_Tree)
