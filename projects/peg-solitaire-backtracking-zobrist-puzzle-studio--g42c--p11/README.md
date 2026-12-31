# 孔明棋 64 位 Zobrist 哈希回溯求解器与交互棋盘

- **批次 / 槽位**：`20270101-g42c` / `P11`
- **类别**：`B`（探索研发：`False`，真实需求：`False`）
- **入口**：`web/index.html`
- **当前阶段**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

标准 33 孔英式孔明棋（Peg Solitaire）交互游戏与增量 64 位 Zobrist 置换表回溯求解引擎，支持区分无解局面与节点预算截断，并附交互式 HTML5 Canvas 棋盘。

## 核心机制与 V2 实测结果

V1 实测暴露并修复了 ENGLISH_MASK 越界格字符冲突；V2 按 R5 评审意见将 frozenset 置换表升级为增量异或 64 位 Zobrist 整数哈希，新增 SearchResult(solution, nodes, truncated) 清晰区分真无解与预算耗尽。

## 快速运行与复验

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## 参照项目与差距分析

- https://github.com/robx/pzprjs
- https://github.com/sabo2/pzprjs
- https://github.com/grantjenks/python-sortedcontainers

- 本作品针对上述参照项目的体量或通用抽象，实现了轻量级、零外部重依赖、可直接单命令复现与单测验证的独立教学/工程版本，并补齐了边界防护与对抗评审回归测试。

## 真实需求证据

- 无（非真实需求安全审计配额项）
