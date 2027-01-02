# 文本编辑器核心缓冲区数据结构引擎 (Gap Buffer vs Coalescing Piece Table vs AVL Rope)

- **槽位 / 批次**: `P15` / `20261230-g20z`
- **分类**: `G` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `src/editor_buffers.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

纯 Python 实现三大现代文本编辑器核心数据结构：Gap Buffer、支持连续追加合并的 Piece Table 与带叶子合并的 AVL 自平衡 Rope，并通过随机等价差分与 2,000 次顺序追加压测验证。

## 核心机制

将 Rope 升级为 AVL 高度自平衡连接（支持左右单双旋与 ≤64 字符相邻叶子自动合并），彻底杜绝顺序追加退化为链表的 RecursionError；同时为 PieceTable 增加连续尾部/相邻插入块合并。

## V2–V3 实测结果与验收结论

V2 单元测试全通：200 步随机插删中三实现与 Python 字符串 100% 字符等价；2,000 次连续追加后 AVL Rope 树高 <20（零栈溢出），PieceTable 合并为仅 1 个 piece，负 init_gap 与越界删除安全抛出异常。

## V2 独立对抗评审整改摘要

- 为 RopeBuffer 实现 AVL 高度自平衡旋转与叶子节点合并，彻底消除顺序编辑 RecursionError。
- 为 PieceTable 增加连续追加块合并、为 GapBuffer 增加 init_gap<0 防护，并新增 2,000 步顺序压测与越界测试。

## 参考项目与文献

- https://www.cs.tufts.edu/comp/150FP/archive/hans-boehm/ropes.pdf
- https://www.cs.unm.edu/~crowley/papers/sds.pdf
- https://code.visualstudio.com/blogs/2018/03/23/text-buffer-reimplementation
