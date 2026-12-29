# P07 · SQLite Schema Diff Migrator (`sqlite-schema-diff-migrator--g1a4--p07`)

> 批次 `20261230-g1a4` · 类别：**C/G 实用开发工具** · 标签：**真实需求** · 当前阶段：**V1**

## 1. 真实需求证据
- [`drizzle-orm#5782`](https://github.com/drizzle-team/drizzle-orm/issues/5782) (2026-05-19)：在 `BEGIN...COMMIT` 事务内执行 `PRAGMA foreign_keys=OFF` 在 SQLite 中无效，导致父表重建时触发 `ON DELETE CASCADE` 静默清空全部子表数据。
- [`laravel#62924`](https://github.com/laravel/framework/issues/62924) (2026-12-14) 与 [`ariga/atlas#3317`](https://github.com/ariga/atlas/issues/3317) (2025-01-15)：父表重建失败遗留临时表或未恢复外键约束。

## 2. 优秀参照
- [ariga/atlas](https://github.com/ariga/atlas)、[sqldef/sqldef](https://github.com/sqldef/sqldef)、[simonw/sqlite-utils](https://github.com/simonw/sqlite-utils)。本工具专注 SQLite 12 步安全表重建，强制在事务外关闭 `PRAGMA foreign_keys`，在临时副本沙箱干跑校验 `PRAGMA foreign_key_check` 与全表行数零丢失。

## 3. 运行与验证
```bash
python3 -m unittest tests/test_migrator.py -v
```
