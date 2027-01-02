# 后缀数组 O(n log n) 基数倍增与 Kasai O(n) LCP 模式检索仿真器

- **批次 / 槽位**: `20261230-g16v` / `P15`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/suffix_array.py`
- **独立评审**: 1 独立评审 (Interactive & Systems)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

从零实现支持任意 Unicode 字符集的真 O(n log n) 两趟计数排序前缀倍增后缀数组、Kasai O(n) 最长公共前缀（LCP）数组、O(m log n) 二分模式检索、最长重复子串（LRS）与本质不同子串计数引擎。

## 核心机制

通过字符坐标压缩 + 每轮两趟稳定计数排序取代 Python 比较排序，严格达成 O(n log n) 理论复杂度并兼容中英文 Unicode 文本。

## V2–V3 实测结果与验收结论

Python 单元测试 2/2 通过，精确验证 banana/aaaa/空串/中文 Unicode 的后缀数组、Kasai LCP、最长重复子串与本质不同子串数。

## V2 独立对抗评审整改摘要

- 将前缀倍增内部的 O(n log n) 比较排序升级为两趟计数排序（基数排序），使总复杂度真正达到文档声明的 O(n log n) 而非 O(n log² n)。
- 在 build_lcp_kasai 增加 len(sa)==len(s) 长度校验，补充空串、全同串、中文 Unicode 与无匹配边界测试。

## 参考项目与文献

- https://epubs.siam.org/doi/10.1137/0222058
- https://www.semanticscholar.org/paper/Linear-Time-Longest-Common-Prefix-Computation-in-Kasai-Lee/f5e5f365acc6f00c014c523c65efd9df6cee2606
- https://cp-algorithms.com/string/suffix-array.html
