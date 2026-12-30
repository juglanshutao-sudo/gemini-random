# 前缀树、基数压缩树与 Aho-Corasick 多模式自动机模拟器 (Trie/Radix/AC Automaton Sim)

- **批次 / 槽位**: `20261230-g15u` / `P15`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/string_index_sim.py`
- **独立评审**: 1 独立评审 (Interactive / Physics / Systems)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

从零实现标准前缀树（Trie）、支持插入分裂与删除重合并的基数压缩树（Radix/Patricia Tree）以及线性时间多模式匹配 Aho-Corasick 自动机，直观对比节点压缩率与匹配一致性。

## 核心机制

RadixTree 在删除词条后自动递归裁剪空叶并将退化的单子非终止内部节点与其子节点边标签重新合并；Aho-Corasick 去重模式集并按 BFS 构建失配转移与输出链。

## V2–V3 实测结果与验收结论

通过 RadixTree 节点压缩率验证、先长后短前缀插入与 delete() 边重合并节点回收测试，以及 Aho-Corasick 含重复模式与暴力子串搜索 100% 一致性测试。

## V2 独立对抗评审整改摘要

- 修复 AhoCorasick 传入重复模式时重复输出同一命中的缺陷（按序去重）。
- 为 RadixTree 新增完整的 delete() 实现及单子节点边标签自动重合并逻辑，并补充前缀后插与暴力对拍单测。

## 参考项目与文献

- https://cr.yp.to/bib/1975/aho.pdf
- https://oneofus.la/have-emacs-will-hack/files/PatriciaTrie-JACM1968.pdf
- https://cp-algorithms.com/string/aho_corasick.html
- https://arxiv.org/pdf/1403.1305
