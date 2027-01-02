# 多模式字符串匹配引擎对比模拟器 (Aho-Corasick vs Commentz-Walter vs Naive)

- **槽位 / 批次**: `P16` / `20261230-g18x`
- **分类**: `G` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `src/multipatt.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

对比经典 Aho-Corasick 自动机（BFS 失配链接 + 输出链）、简化逆向跳表 Commentz-Walter 以及朴素逐词扫描在多模式字典（含重叠模式与空模式防护）下的精确匹配位置集合。

## 核心机制

构建完整字典失配转移表与输出链接确保全部重叠子串零漏报，并对重复模式与极端字符集进行一致性对拍。

## V2–V3 实测结果与验收结论

V2 单元测试全通，验证 Aho-Corasick 与 Commentz-Walter 在重叠词、前缀共享与 Unicode 文本下与朴素扫描结果 100% 一致。

## V2 独立对抗评审整改摘要

- 补齐空模式字符串过滤/异常防护与重叠匹配输出链完整遍历。
- 加固大字符集与无匹配文本边界回归测试。

## 参考项目与文献

- https://cr.yp.to/bib/1975/aho.pdf
- https://www.semanticscholar.org/paper/A-String-Matching-Algorithm-Fast-on-the-Average-Commentz-Walter/aa953d077bcdecd6a879f8207bdd2180306b0c8d
- https://cp-algorithms.com/string/aho_corasick.html
- https://en.wikipedia.org/wiki/Aho%E2%80%93Corasick_algorithm
