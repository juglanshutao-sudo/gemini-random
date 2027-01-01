# 数据库页内槽位堆存储引擎 (PostgreSQL/InnoDB Slotted Page) 与原子页内紧缩实现

- **项目编号**：`slotted-page-heap-storage-engine--gem91n6--p16`（批次 `20270101-gem-91n6` · 槽位 `P16`）
- **分类**：`E` — 核心数据结构与存储引擎内核
- **迭代状态**：`V3` 已完成（独立评审数：`1`）

## 简介与核心结果

零依赖纯 Python 4 KB 固定页长双向增长槽位页（Slotted Page）存储引擎，支持变长记录插入、O(1) 槽位寻址、就地/重分配更新、墓碑删除、原位碎片紧缩（Compaction）与空间不足时原子回滚；3000 步随机模糊测试（41 存活记录、10 次紧缩、5000 次操作 5.58 ms）与原子更新回滚测试 100% 通过。

## 快速运行

- 入口文件：`slotted_page.py`
- 运行方式：`python3 slotted_page.py`

## V0–V3 迭代与独立评审修复

- **V0**：完成历史批次去重登记与权威参照调研。
- **V1**：完成核心功能实现、单元测试/验证器/12 种子基准实验。
- **V2**：由 1 名独立只读子智能体执行代码与实验审查。
- **V3**：根据独立评审在 SlottedPage.update() 中增加 isinstance(payload, (bytes, bytearray)) 类型校验，防止非字节载荷触发隐式切片异常。

## 权威参照（References）

- [PostgreSQL Official Documentation — Database Page Layout (Slotted Page)](https://www.postgresql.org/docs/current/storage-page-layout.html)
- [CMU 15-445/645 Database Systems — Database Storage (Slotted Pages)](https://15445.courses.cs.cmu.edu/)
- [A. Silberschatz, H. F. Korth & S. Sudarshan, Database System Concepts (7th ed., Ch. 13)](https://www.db-book.com/)
