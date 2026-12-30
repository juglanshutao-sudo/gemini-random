# 围栏可见环（Bag / Corral）逻辑谜题交互实验室与唯一解验证器

- **项目编号**: `bag-corral-loop-puzzle-lab--gem30e7--p04`
- **所属批次**: `20261230-gem-30e7` (`P04`)
- **类别**: `B` — 组合逻辑谜题与唯一解穷举验证实验室
- **入口文件**: `index.html`
- **探索研发项目**: `否 (1 名独立评审)`
- **真实需求证据**: `否`

## 简介

实现经典 Nikoli Corral / Bag 可见格数闭环谜题交互棋盘与实时拓扑校验（简单约当闭环、无内部空洞、无对角捏点、所有数字位于环内且四向可见格数精确匹配），配套 verify_corral.py 穷举全部 2^16 状态证明 2 道 4×4 谜题 SOLUTIONS=1。

## 迭代与独立评审复验（V0–V3）

- **V0**: 零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**: 实现核心程序与验证脚本/基准测试并完成首轮运行验证。
- **V2**: 组织 1 名独立只读子智能体执行代码、安全性与方法学审计。
- **V3**: 独立评审员 #1 PASS：verify_corral.py 穷举证明两题 SOLUTIONS=1 且与前端嵌入解及连通/无捏点校验完全一致。

## 权威参考资料

- [Nikoli Official Rules: Bag / Corral](https://www.nikoli.co.jp/en/puzzles/bag/)
- [Wikipedia: Corral (puzzle)](https://en.wikipedia.org/wiki/Corral_(puzzle))
- [Friedman, E. (2002). Corral Puzzles are NP-complete.](https://erich-friedman.github.io/papers/corral/corral.html)
