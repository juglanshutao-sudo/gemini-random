# P16 — Burrows–Wheeler 变换（BWT）、LF 逆变换与检查点 FM-Index 反向搜索算法引擎

- **项目 ID**：`burrows-wheeler-fm-index-engine--gem33b2--p16`
- **所属批次**：`20261231-gem-33b2`
- **类别**：`E`（数据结构、算法引擎与差分验证）
- **入口文件**：`bwt_fm_engine.py`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

纯 Python 实现倍增后缀数组（O(n log² n)）、Burrows–Wheeler 变换、32 步长检查点 Occ/C 表、O(|P|) 反向搜索 count()/locate() 及经典 row-0 LF-Mapping 精确逆变换，通过 1,500 次随机差分预言机校验与 n=25,000 DNA 串压力测试。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`bwt_fm_engine.py`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #2 发现 inverse_bwt() 中残留一段冗余 O(n) LF-walk 死循环（MAJOR），且 _build_sa_doubling 注释应修正为 O(n log² n)（MINOR）。
- **V3**：V3 移除 inverse_bwt() 死循环并修正复杂度注释，复验 --self-test 1500 次差分预言机 + 逆变换 + n=25,000 压力测试全部通过。

## 权威参照

- [Burrows, M. & Wheeler, D. J. (1994) — A Block-sorting Lossless Data Compression Algorithm, DEC SRC Research Report 124](https://www.hpl.hp.com/techreports/Compaq-DEC/SRC-RR-124.pdf)
- [Ferragina, P. & Manzini, G. (2000) — Opportunistic Data Structures with Applications (FM-Index), IEEE FOCS](https://doi.org/10.1109/SFCS.2000.892127)
- [Manber, U. & Myers, G. (1993) — Suffix Arrays: A New Method for On-Line String Searches, SIAM J. Comput.](https://doi.org/10.1137/0222058)
