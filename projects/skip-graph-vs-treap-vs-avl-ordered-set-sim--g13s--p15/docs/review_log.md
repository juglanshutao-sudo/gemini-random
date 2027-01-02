# Review & Remediation Log — P15 (skip-graph-vs-treap-vs-avl-ordered-set-sim--g13s--p15)

- **Batch**: `20261230-g13s`
- **Review Coverage**: 1 independent reviewer (Interactive/Visual/Systems)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_library`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 修复 BLOCKER：重构 `TreapSet.delete` 使用通用 `_split_le` 替代 `key - 1` 整数假设，彻底支持浮点数与字符串等任意可比较键类型。
- 为三种数据结构统一补齐 `predecessor` 与 `successor` 查询接口，并新增一键对比 CLI 基准入口。

## Post-Remediation Verification

全部 V2 有序集合一致性与边界测试 PASS：在随机插删序列、浮点数键与字符串键上，AVL、Treap 与 SkipList 的中序遍历、范围查询、`predecessor` 与 `successor` 结果与参考有序列表 100% 一致，CLI 基准入口运行正常。
