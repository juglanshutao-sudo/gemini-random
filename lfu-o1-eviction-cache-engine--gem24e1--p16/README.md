# 严格 O(1) LFU 频次桶淘汰缓存引擎

- **项目 ID**：`lfu-o1-eviction-cache-engine--gem24e1--p16`
- **批次**：`20261230-gem-24e1`（槽位 `P16`）
- **类别**：D · 高可靠算法与数据结构引擎
- **入口文件**：`lfu_cache.py`
- **当前状态**：已完成（V3） · 独立评审数：1

## 项目概述

基于双向频次桶链表 + 桶内 LRU 双向链表的严格 O(1) LFU 缓存引擎（Shah, Mitra & Matani 2010），实现 get/put/delete 全操作 O(1) 复杂度、capacity=0 边界保护、前驱/后继双向指针不变式校验与 2000 步差分模糊测试。

## V0—V3 迭代摘要

- **V0**：完成与历史 368 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成实现与自动化自测/实验验证。
- **V2**：接受 1 名独立只读评审审计。
- **V3**：修复 CRITICAL 级别 delete() 在清空最小频次桶时调用 min(self.buckets) 退化为 O(B) 的问题，重构为双向频次桶链表实现真正 O(1) delete()，并补齐 prev 指针不变式与命中率计数器断言。

## 权威参考资料

- [K. Shah, A. Mitra & D. Matani (2010) — An O(1) Algorithm for Implementing the LFU Cache Eviction Scheme](http://dhruvbird.com/lfu.pdf)
- [Wikipedia — Least Frequently Used (LFU)](https://en.wikipedia.org/wiki/Least_frequently_used)
- [LeetCode 460 — LFU Cache Formal Specification](https://leetcode.com/problems/lfu-cache/)
