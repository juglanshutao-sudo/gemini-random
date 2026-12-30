# 重链剖分（Heavy-Light Decomposition）与迭代线段树路径查询引擎

- **项目 ID**：`heavy-light-decomp-path-engine--gem29d6--p16`
- **所属批次**：`20261230-gem-29d6`（槽位 `P16`）
- **类别**：`D` — 高密度算法与数据结构交互式引擎
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`hld_engine.py`

## 简介

纯 Python 非递归迭代实现的重链剖分（HLD）+ 迭代线段树动态树引擎，支持任意有根树的 O(log² n) 路径和与路径最大值查询、O(log n) 单点更新与最近公共祖先（LCA），并通过 1,170+ 随机差分查询与超大负整数回归测试。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #2 MINOR 已全量修复并复验：将 `_max` 哨兵从 `-10**18` 升级为 `-math.inf`，彻底支持 Python 任意精度超大负整数（如 `-10**19`），1,170+ 差分查询与越界回归全通过。

## 快速运行与复现

```bash
python3 hld_engine.py --self-test
```

## 权威参照（≥ 3 个）

- [Sleator, D. D. & Tarjan, R. E. (1983). A data structure for dynamic trees. JCSS, 26(3), 362-391.](https://doi.org/10.1016/0022-0000(83)90006-5)
- [CP-Algorithms — Heavy-light decomposition](https://cp-algorithms.com/graph/hld.html)
- [Heavy path decomposition — Wikipedia](https://en.wikipedia.org/wiki/Heavy_path_decomposition)
