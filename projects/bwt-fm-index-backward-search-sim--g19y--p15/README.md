# Burrows-Wheeler 变换 (BWT) 与 FM-Index 反向精确匹配引擎

- **槽位 / 批次**: `P15` / `20261230-g19y`
- **分类**: `G` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `src/fm_index.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

纯 Python 实现的 Burrows-Wheeler 变换（BWT）、LF-Mapping 精确逆变换与带抽样 Occ 检查点/后缀数组的 FM-Index 压缩全文索引，支持 O(|P|) 反向精确计数与全量匹配位置定位。

## 核心机制

通过 C 表（字典序累积计数）与检查点 Occ(c, r) 表实现 O(|P|) 反向搜索区间收缩，并支持按固定步长抽样后缀数组以平衡内存与定位速度。

## V2–V3 实测结果与验收结论

V2 补齐哨兵字符冲突防护与 `invert_bwt` 无损还原回归测试，单元测试覆盖重复 DNA/英文子串计数、全量位置定位、空模式与缺失字符边界。

## V2 独立对抗评审整改摘要

- 当原文本包含默认哨兵字符时显式报错防止 LF-Mapping 静默错乱。
- 补齐 `invert_bwt` 端到端无损还原测试与空串/超长模式边界用例。

## 参考项目与文献

- https://www.cs.jhu.edu/~langmea/resources/burrows_wheeler.pdf
- https://www.khoury.northeastern.edu/home/pandey/courses/cs7280/spring25/papers/fmindex.pdf
- https://www.semanticscholar.org/paper/Indexing-compressed-text-Ferragina-Manzini/43b52543490aa654705afad0dd6825180ff1b066
- https://en.wikipedia.org/wiki/FM-index
