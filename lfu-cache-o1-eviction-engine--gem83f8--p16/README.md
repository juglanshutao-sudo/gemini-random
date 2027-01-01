# O(1) 频次桶双向链表 LFU 缓存淘汰引擎

- **批次 / 槽位**：`20270101-gem-83f8` / `P16`
- **分类**：Cat E | **探索项目**：否 | **真实需求证据**：否 | **独立评审**：1 名
- **入口文件**：`lfu_cache.py`
- **当前状态**：已完成（V0 → V3 全周期闭环）

## 项目简介

基于哈希表 + 频次桶双向链表实现的严格 O(1) 最不经常使用 (LFU) 缓存淘汰引擎（同频次按 LRU 淘汰），内置 3,000 步随机操作差分模糊测试（对比 O(N) 参考实现全量一致）、cap=0 边界测试及 10,000 次操作吞吐基准（实测 2.26 ms）。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心算法/交互界面/安全规则集并完成首轮自动化自测与基准实验。
- **V2**：组织 1 名独立评审员开展代码、实验与安全审查。
- **V3**：独立评审 Reviewer-A 判定 PASS：3,000 步差分模糊测试零偏差、capacity=0 边界正确处理、10,000 次混合读写耗时 2.26 ms。

## 参考资料

- [Shah, Mitra & Matani (2010) — An O(1) Algorithm for Implementing the LFU Cache Eviction Scheme](http://dhruvbird.com/lfu.pdf)
- [Wikipedia — Least Frequently Used (LFU)](https://en.wikipedia.org/wiki/Least_frequently_used)
- [LeetCode 460 — LFU Cache Problem Specification](https://leetcode.com/problems/lfu-cache/)
