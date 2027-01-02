# V0–V3 迭代与对抗评审记录 — P14 (manacher-eertree-palindromic-tree-engine--g35y--p14)

## 1. 参照项目调研与差距分析
- https://github.com/rapidfuzz/RapidFuzz
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/numpy/numpy

- **差距分析**：相较教科书式 '^#...#$' 字符串拼接实现在特殊字符上直接崩溃，本引擎采用不可碰撞对象哨兵并与 Eertree 自动机互验本质不同回文计数与频次。

## 2. 独立对抗评审覆盖
- **评审配置**：1 independent QA reviewer (R5 Systems/Interactive QA)
- **视觉/界面验证**：`not_applicable_python_engine`

## 3. 评审缺陷与 V2 整改闭环
- R5 (QA, P0): 根除 manacher_longest('^#$') 哨兵字符碰撞 IndexError 崩溃，改用唯一 object() 哨兵序列并添加特殊字符回归测试。

## 4. V3 最终复验结论
- **实测结果**：Manacher & Eertree 100% cross-validated on random, Unicode, and sentinel-char ('^#$') inputs; unittest PASS.
- **自动化测试**：`unittest` 全部通过（`tests_passed: true`）。
- **交付状态**：`V3` / `completed_local_pending_remote_push`（因沙箱无 GitHub PAT，随完整多分支归档交付）。
