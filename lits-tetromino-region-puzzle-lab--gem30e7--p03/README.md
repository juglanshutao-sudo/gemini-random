# LITS 四格骨牌分区谜题交互实验室与唯一解穷举验证器

- **项目编号**: `lits-tetromino-region-puzzle-lab--gem30e7--p03`
- **所属批次**: `20261230-gem-30e7` (`P03`)
- **类别**: `B` — 组合逻辑谜题与唯一解穷举验证实验室
- **入口文件**: `index.html`
- **探索研发项目**: `否 (1 名独立评审)`
- **真实需求证据**: `否`

## 简介

实现经典 Nikoli LITS 四格骨牌分区逻辑谜题交互棋盘与全规则实时校验（每区唯一 L/I/T/S 骨牌、同型不相邻、全局连通、禁止 2×2 黑块），配套 verify_lits.py 对 2 道 5×5 谜题完成穷举回溯证明 SOLUTIONS=1。

## 迭代与独立评审复验（V0–V3）

- **V0**: 零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**: 实现核心程序与验证脚本/基准测试并完成首轮运行验证。
- **V2**: 组织 1 名独立只读子智能体执行代码、安全性与方法学审计。
- **V3**: 独立评审员 #1 PASS（含 1 项 MINOR 清理）：verify_lits.py 两题均证明 SOLUTIONS=1 且与前端嵌入解逐格一致；V3 已清理残留开发注释并通过 Node vm.Script 校验。

## 权威参考资料

- [Nikoli Official Rules: LITS](https://www.nikoli.co.jp/en/puzzles/lits/)
- [Wikipedia: LITS (logic puzzle)](https://en.wikipedia.org/wiki/LITS)
- [Golomb, S. W. (1994). Polyominoes: Puzzles, Patterns, Problems, and Packings.](https://press.princeton.edu/books/paperback/9780691024448/polyominoes)
