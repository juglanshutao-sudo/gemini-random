# Order-M B-Tree 页分裂/合并与 WAL 持久化存储引擎

- **批次与槽位**：`20261231-g34x` / `P15`
- **分类**：`G`（交互/系统引擎）
- **当前阶段**：`V3`（已完成 V0–V3 迭代与独立对抗评审整改）
- **主入口**：`src/btree_engine.py`

## 项目概述
面向数据库内核教学与验证的 Order-M B-Tree 存储引擎，支持节点满页分裂、删除借键/合并、范围扫描、完整树不变量校验以及带 CRC32 校验和与 Checkpoint 截断的预写日志 (WAL) 恢复。

## 核心机制与 V2 整改亮点
V2 修复 verify_invariants 损坏的下界检查（max >= key）、修复 delete() 对 None 值键的误判，并为 WAL 补齐 CRC32 损坏行检测与 checkpoint 重放机制。

> **实测结论**：随机插入/删除后严格通过全树平衡与键序不变量校验，WAL CRC32 故障恢复可靠。

## 参考项目与差距分析
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy

**差距分析**：SortedContainers 侧重内存有序列表，不提供 B-Tree 显式页分裂/合并过程与 WAL 崩溃恢复。本项目完整呈现页级不变量维护与持久化恢复闭环。

## 快速运行与测试
```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
