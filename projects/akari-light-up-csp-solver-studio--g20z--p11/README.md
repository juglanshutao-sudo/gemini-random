# Akari (Light Up) 约束满足传播求解器与交互式谜题工作室

- **槽位 / 批次**: `P11` / `20261230-g20z`
- **分类**: `A` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `web/index.html`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `blocked_by_sandbox_chromium_zygote`）

## 简介

基于数字墙邻居单位传播与 MRV 回溯的 Akari（点灯）约束满足求解器（Python）配交互式 5×5 网格前端（Web），支持唯一解验证、冲突检测与无解快速剪枝。

## 核心机制

将数字墙满额禁置与余量强制点灯抽象为不动点单位传播算子，每步递归前先收敛所有确定性推论，再按最小剩余值（MRV）分支，并对非矩形/非法字符与越界灯泡做严格校验。

## V2–V3 实测结果与验收结论

V2 单元测试与 node --check 全通：在可证唯一解的 5×5 Akari 盘面上精确返回 len(sols)==1 并通过 is_valid_akari 核验；无解盘面返回空列表，越界灯泡返回 False，锯齿非矩形盘面正确抛出 ValueError。

## V2 独立对抗评审整改摘要

- 加入数字墙邻居不动点单位传播（强制放灯与满额禁置）以大幅削减搜索树。
- 补齐矩形盘面、合法字符、max_solutions>=1 与 is_valid_akari 坐标越界校验，升级为唯一解严格断言与无解测试。

## 参考项目与文献

- https://www.nikoli.co.jp/en/puzzles/akari/
- https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/lightup.html
- https://www.jstage.jst.go.jp/article/transinf/advpub/0/advpub_2025FCP0003/_article
- https://ceur-ws.org/Vol-589/paper01.pdf
