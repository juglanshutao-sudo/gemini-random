# Piece Table 不可变追加式文本缓冲区引擎（含事务 Undo/Redo）

- **项目 ID**：`piece-table-text-buffer-engine--gem26a3--p16`
- **所属批次**：`20261230-gem-26a3`（槽位 `P16`）
- **类别**：`D` — 核心算法与数据结构工程实现
- **状态**：`已完成 (V3)`
- **独立评审人数**：`1`
- **主入口**：`piece_table.py`

## 简介

实现 VS Code / AbiWord 同源的 Piece Table 文本编辑核心引擎：只读原始缓冲区 + 只追加修改缓冲区 + 不可变 Piece 切片描述符 + 零污染事务 Undo/Redo 栈 + line_count()，通过 2,000 步随机插入/删除/切片/撤销/重做与 Python str 差分对拍测试。

## V2 独立评审与 V3 修复复验

独立评审 #2 PASS：确认追加式只读缓冲、无操作零污染快照、越界拦截与 Undo/Redo 不变量全部成立，指出文档字符串提及 line_count；V3 已补齐 line_count() 并复验 2,000 步差分测试 PASS。

## 权威参考资料

- [Text Buffer Reimplementation — Visual Studio Code Engineering Blog](https://code.visualstudio.com/blogs/2018/03/23/text-buffer-reimplementation)
- [Crowley, C. (1998). Data Structures for Text Sequences. University of New Mexico](https://www.cs.unm.edu/~crowley/papers/sds.pdf)
- [Piece table — Wikipedia](https://en.wikipedia.org/wiki/Piece_table)
