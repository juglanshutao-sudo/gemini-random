# Burst Trie 突发分裂字符串词典引擎与 3000 步模糊验证器

- **项目编号**：`burst-trie-string-dict-engine--gem115n2--p16`
- **所属批次**：`20270102-gem-115n2`（Slot `P16`）
- **类别**：E. 动力系统、混沌与数据结构引擎
- **阶段与状态**：`V3` · `已完成`
- **入口文件**：`burst_trie.py`
- **独立评审数**：1 名独立只读子智能体

## 项目摘要

依据 Heinz, Zobel & Williams (2002) 实现可配置分裂阈值与前缀查询的 Burst Trie 缓存友好字符串词典，通过 3,000 步随机插入/删除/前缀枚举/有序遍历模糊对拍（vs Python set，26 次容器分裂）及 20,000 词插入（23.4 ms）/查询（14.6 ms）基准自测。

## 复现与验证

```bash
python3 burst_trie.py --self-test
```

## 迭代记录（V0—V3）

- **V0**：完成历史 1,824 个项目零重叠查重并在 `lab/coordination` 分支完成第 115 批登记。
- **V1**：完成核心可运行实现、单元测试/自检脚本及探索项目 12 种子对照实验与基准图表生成。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：独立评审 A 给出一次性 PASS（代码正确性、分裂逻辑与模糊测试全部达标），V3 复跑 --self-test 再次确认全量通过。

## 权威参照（≥3）

- [Heinz, S., Zobel, J., & Williams, H. E. (2002) — Burst Tries: A Fast, Efficient Data Structure for String Keys, ACM TOIS 20(2): 192–223](https://doi.org/10.1145/506309.506312)
- [Askitis, N. & Zobel, J. (2005) — Cache-Conscious Collision Resolution in String Hash Tables, SPIRE 2005](https://doi.org/10.1007/11575832_11)
- [Wikipedia — Burst trie](https://en.wikipedia.org/wiki/Burst_trie)
