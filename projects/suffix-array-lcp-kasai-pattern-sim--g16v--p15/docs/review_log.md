# Review & Remediation Log — P15 (suffix-array-lcp-kasai-pattern-sim--g16v--p15)

- **Batch**: `20261230-g16v`
- **Review Coverage**: 1 independent adversarial reviewer (Interactive & Systems)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_cli_tool`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 将前缀倍增内部的 O(n log n) 比较排序升级为两趟计数排序（基数排序），使总复杂度真正达到文档声明的 O(n log n) 而非 O(n log² n)。
- 在 build_lcp_kasai 增加 len(sa)==len(s) 长度校验，补充空串、全同串、中文 Unicode 与无匹配边界测试。

## Post-Remediation Verification

Python 单元测试 2/2 通过，精确验证 banana/aaaa/空串/中文 Unicode 的后缀数组、Kasai LCP、最长重复子串与本质不同子串数。
