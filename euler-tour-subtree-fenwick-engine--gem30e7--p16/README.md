# 迭代欧拉序（Euler Tour）与树状数组（Fenwick Tree）子树聚合查询引擎

- **项目编号**: `euler-tour-subtree-fenwick-engine--gem30e7--p16`
- **所属批次**: `20261230-gem-30e7` (`P16`)
- **类别**: `D` — 高性能数据结构与核心算法引擎
- **入口文件**: `euler_tour.py`
- **探索研发项目**: `否 (1 名独立评审)`
- **真实需求证据**: `否`

## 简介

实现无递归栈溢出风险的迭代 DFS 欧拉序树拍平引擎与 O(n) 建树 Fenwick Tree，支持 O(log n) 单点增量/赋值更新、O(log n) 子树和查询与 O(1) 祖先判定，配套 1,500 次随机树差分对拍与 n=5,000 深链压力测试。

## 迭代与独立评审复验（V0–V3）

- **V0**: 零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**: 实现核心程序与验证脚本/基准测试并完成首轮运行验证。
- **V2**: 组织 1 名独立只读子智能体执行代码、安全性与方法学审计。
- **V3**: 独立评审员 #2 PASS：确认迭代 DFS 欧拉区间连续、O(n) Fenwick 构造正确、环/断图/越界校验严密，1,500 次差分查询与 n=5,000 深链测试全部通过。

## 权威参考资料

- [Fenwick, P. M. (1994). A new data structure for cumulative frequency tables. Software: Practice and Experience, 24(3).](https://doi.org/10.1002/spe.4380240306)
- [CP-Algorithms: Fenwick Tree & Euler Tour Technique](https://cp-algorithms.com/data_structures/fenwick.html)
- [Tarjan, R. E. & Vishkin, U. (1985). An Efficient Parallel Biconnectivity Algorithm (Euler Tour Technique). SIAM J. Comput.](https://doi.org/10.1137/0214061)
