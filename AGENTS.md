# AGENTS.md — Gemini Random 自主研发实验室

本仓库 `juglanshutao-sudo/gemini-random` 是独立于 `codex-random` 的 **Gemini Random 自主研发实验室** 私有仓库。

## 核心硬规则（精简稳定版）
1. **最高目标**：以自身能力上限为开发目标，追求直接可体验、有完整机制与真实验证的独立作品。
2. **目录隔离**：每个项目独占 `<slug>--<batch-short>--pXX/` 目录；禁止子目录再 `git init`；禁止暗依赖其他项目路径或绝对路径。
3. **批次与防撞题**：并发对话彼此平级，使用唯一 `batch_id`、独立工作分支 `batch/<batch_id>`，并在 `lab/coordination` 分支的 `registry/<batch_id>/P01.json..P16.json` 登记选题。
4. **配额标准（create_batch）**：每批固定 16 项；至少 4 项探索研发（每项至少 3 名独立评审）、至少 4 项真实需求证据；每项至少研究 3 个真实优秀参照；完成 V0—V3 实质迭代。
5. **诚实记录**：禁止虚构子智能体、评审通过、测试结果或用户数据；存在环境限制时如实记录。
6. **提交边界**：禁止强推、禁止覆盖他人批次文件、禁止提交密钥或凭据、禁止向 `codex-random` 写入。
7. **确定性索引**：`_lab/catalog/` 与根 `README.md` 作品目录均由 `_lab/scripts/build_catalog.py` 从各项目 `project.json` 自动派生。

完整规范见根目录《`Gemini_自主研发实验室_项目说明书_v1.md`》。
